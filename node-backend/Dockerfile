FROM node:22-bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends openssl && rm -rf /var/lib/apt/lists/*
WORKDIR /srv/node-backend
COPY package*.json ./
COPY prisma prisma
RUN npm ci && npx prisma generate
COPY . .
RUN npm run build
USER node
CMD ["sh","-c","npm run migrate && node dist/seed.js && npm start"]
