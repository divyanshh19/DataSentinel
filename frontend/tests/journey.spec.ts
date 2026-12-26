import { test, expect } from '@playwright/test'
import { randomUUID } from 'crypto'
test('isolated data quality, evidence review and recovery', async ({ page, request }) => {
  const email = randomUUID() + '@example.org',
    password = randomUUID()
  const register = await request.post('/api/auth/register', {
    data: { email, password, name: 'QA Engineer', organization: 'Journey' },
  })
  expect(register.status()).toBe(200)
  await page.goto('/')
  await page.getByLabel('Email address').fill(email)
  await page.getByLabel('Password').fill(password)
  await page.getByRole('button', { name: 'Sign in' }).click()
  const nav = async (name: string) =>
    page.locator('nav a').filter({ hasText: name }).first().click({ timeout: 12000 })
  const click = async (name: string) =>
    page.getByRole('button', { name, exact: true }).first().click({ timeout: 15000 })
  await nav('Data Sources')
  await page.getByLabel('Dataset name').fill('Returns')
  await page
    .locator('input[type=file]')
    .setInputFiles({
      name: 'returns.csv',
      mimeType: 'text/csv',
      buffer: Buffer.from('code,amount\nA,10\nA,-5\nB,15\n'),
    })
  await click('Upload CSV')
  await expect(page.getByText('Dataset connected')).toBeVisible()
  await nav('Validation Rules')
  await page.locator('select[name=field]').selectOption('amount')
  await page.locator('select[name=kind]').selectOption('RANGE')
  await page.getByLabel('Parameter').fill('0,100')
  await click('Save rule')
  await expect(page.getByText('Rule saved')).toBeVisible()
  await nav('Pipelines')
  await page.getByLabel('Pipeline name').fill('Daily returns')
  await click('Create pipeline')
  await click('Run')
  await expect(page.getByText('succeeded').first()).toBeVisible()
  await page.reload()
  await nav('Data Quality')
  await expect(page.getByText('66.67%').first()).toBeVisible()
  await page.getByText('Raw values').click()
  await expect(page.getByText(/"-5"/)).toBeVisible()
  await nav('Incidents')
  await expect(page.getByText(/Quality .*below/).first()).toBeVisible()
  await nav('AI Investigation')
  await click('Investigate')
  await expect(page.getByRole('cell', { name: 'get_failed_validations', exact: true })).toBeVisible({
    timeout: 80000,
  })
  await expect(page.getByRole('cell', { name: 'search_runbooks', exact: true })).toBeVisible()
  await click('Approve')
  await expect(page.getByText('Review saved')).toBeVisible()
  await nav('Incidents')
  await page.getByLabel('Change status').selectOption('RESOLVED')
  await page.getByPlaceholder('Comment or resolution notes').fill('Reviewed rejected amount with owner')
  page.once('dialog', (dialog) => dialog.accept())
  await click('Update incident')
  await expect(page.locator('span.tag.RESOLVED').first()).toBeVisible()
  await nav('Reports')
  await page
    .locator('select[name=runId]')
    .selectOption({
      label: await page
        .locator('select[name=runId] option')
        .filter({ hasText: 'Daily returns' })
        .first()
        .innerText(),
    })
  await click('Generate report')
  await expect(page.getByText('Report ready')).toBeVisible()
  const download = page.waitForEvent('download')
  await click('PDF')
  expect((await download).suggestedFilename()).toContain('quality.pdf')
  await page.setViewportSize({ width: 390, height: 844 })
  await page.getByLabel('Menu', { exact: true }).click()
  await nav('Overview')
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390)
})
