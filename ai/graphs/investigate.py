import sys
import os
import asyncio
import secrets
import json
from typing import TypedDict
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from langgraph.graph import StateGraph, START, END
from app.models.schema import engine, reports, select, step
from app.core.config import ROOT
from ai.agents.provider import generate


class State(TypedDict, total=False):
    evidence: dict
    incident_id: str
    question: str
    documents: list
    hypotheses: list
    missing: list
    recommendations: list
    provider: str
    usage: dict
    review: str
    node: str


async def investigate(job):
    token = secrets.token_urlsafe()
    org = job["org"]
    opts = job["options"]
    incident = opts["incident"]
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "ai.mcp.server"],
        cwd=str(ROOT),
        env={
            **{
                k: v
                for k, v in os.environ.items()
                if k
                in [
                    "PATH",
                    "SYSTEMROOT",
                    "USERPROFILE",
                    "HOME",
                    "TEMP",
                    "TMP",
                    "DATA_DATABASE_URL",
                    "SERVICE_KEY",
                    "CHROMA_HOST",
                    "VECTOR_SEARCH",
                    "HF_HOME",
                    "HF_HUB_OFFLINE",
                    "EMBEDDING_MODEL",
                    "UPLOAD_DIR",
                ]
            },
            "PYTHONPATH": os.pathsep.join([str(ROOT), str(ROOT / "python-backend")]),
            "TOOL_CAPABILITY": token,
            "DIAGNOSTIC_JOB": job["id"],
            "DIAGNOSTIC_ORG": org,
        },
    )
    with engine.begin() as con:
        existing = con.scalar(
            select(reports.c.state).where(reports.c.run_id == job["id"])
        )
        if not existing:
            con.execute(
                reports.insert().values(
                    org=org,
                    run_id=job["id"],
                    incident_id=incident["id"],
                    state={},
                    review="IN_PROGRESS",
                )
            )
    state = existing or State(
        incident_id=incident["id"],
        question=opts["question"],
        evidence={},
        missing=[],
        documents=[],
        hypotheses=[],
        recommendations=[],
        provider="Diagnostics only · Gemini not configured",
    )
    async with (
        stdio_client(params) as (read, write),
        ClientSession(read, write) as session,
    ):
        await session.initialize()

        async def invoke(tool):
            reply = await asyncio.wait_for(
                session.call_tool(tool, {"capability": token}),
                90 if tool == "search_runbooks" else 12,
            )
            if reply.isError:
                raise ValueError("Tool failed")
            payload = reply.structuredContent or json.loads(reply.content[0].text)
            return payload["value"]

        groups = {
            "context": ["get_incident_details", "get_pipeline_status"],
            "quality": [
                "get_failed_validations",
                "get_quality_score",
                "get_dataset_profile",
                "get_anomaly_details",
            ],
            "schema": ["get_schema_changes"],
            "duplicates": ["get_pipeline_run_history"],
            "logs": ["get_recent_sanitized_logs"],
            "database": ["get_database_health"],
            "history": ["get_historical_incidents"],
            "retrieval": ["search_runbooks"],
        }
        flow = StateGraph(State)

        def node(name):
            async def run(s):
                s = dict(s)
                for tool in groups.get(name, []):
                    if tool in s["evidence"]:
                        continue
                    try:
                        value = await invoke(tool)
                        if tool == "search_runbooks":
                            if not isinstance(value, list):
                                raise ValueError()
                            s["documents"] = value
                        else:
                            s["evidence"][tool] = value
                    except Exception:
                        s["missing"].append("Unavailable diagnostic " + tool)
                if name == "analysis":
                    if os.getenv("GEMINI_MODEL") and os.getenv("GEMINI_API_KEY"):
                        try:
                            analysis, usage = await asyncio.to_thread(
                                generate, s["evidence"], s["documents"], s["question"]
                            )
                            s.update(
                                **analysis,
                                usage=usage,
                                provider="Gemini / " + os.environ["GEMINI_MODEL"],
                            )
                        except Exception:
                            s.update(provider="Diagnostics only · Gemini unavailable")
                    if s["provider"].startswith("Diagnostics"):
                        s["missing"].append(
                            "No model diagnosis. Confirm the cause with the source owner."
                        )
                if name == "recommend":
                    if not s["recommendations"]:
                        s["recommendations"] = [
                            d["action"] + " [" + d["citation"] + "]"
                            for d in s["documents"]
                            if d["action"]
                        ]
                if name == "verify":
                    ids = [d["citation"] for d in s["documents"]] + list(s["evidence"])
                    s["recommendations"] = [
                        r
                        if any("[" + k + "]" in r for k in ids)
                        else "Missing evidence. " + r
                        for r in s["recommendations"]
                    ]
                    if not s["documents"]:
                        s["missing"].append("No supporting runbook retrieved")
                if name == "human_review":
                    s["review"] = "PENDING"
                s["node"] = name
                with engine.begin() as con:
                    con.execute(
                        reports.update()
                        .where(reports.c.run_id == job["id"])
                        .values(
                            state=s,
                            review="PENDING" if name == "report" else "IN_PROGRESS",
                        )
                    )
                    step(con, job, "Investigation", name)
                return s

            return run

        for name in list(groups) + [
            "analysis",
            "recommend",
            "verify",
            "human_review",
            "report",
        ]:
            flow.add_node(name, node(name))
        flow.add_edge(START, "context")
        flow.add_conditional_edges(
            "context",
            lambda s: {
                "SCHEMA": "schema",
                "DUPLICATE": "duplicates",
                "DEPENDENCY": "database",
                "PIPELINE": "logs",
            }.get(incident["kind"], "quality"),
        )
        for name in ["schema", "duplicates"]:
            flow.add_edge(name, "quality")
        chain = [
            "quality",
            "logs",
            "database",
            "history",
            "retrieval",
            "analysis",
            "recommend",
            "verify",
            "human_review",
            "report",
            END,
        ]
        for a, b in zip(chain, chain[1:]):
            flow.add_edge(a, b)
        return await asyncio.wait_for(
            flow.compile().ainvoke(state, {"recursion_limit": 18}), 175
        )
