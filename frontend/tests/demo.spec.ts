import { expect, test } from '@playwright/test';

test('complete live demo flow with real backend results', async ({ page, isMobile }) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.goto('/');
  await expect(page.getByText('Backend connected')).toBeVisible();
  if (process.env.EXPECTED_API_ORIGIN) {
    await expect(page.getByRole('link', { name: 'API docs' })).toHaveAttribute('href', `${process.env.EXPECTED_API_ORIGIN}/docs`);
  }
  await page.getByRole('button', { name: 'Overlapping matches', exact: true }).click();
  await page.getByRole('button', { name: 'Run algorithm', exact: true }).click();
  await expect(page.getByText('Live measurement from KMP')).toBeVisible();
  await expect(page.getByText('Follow the matching process')).toBeVisible();
  await expect(page.locator('.offsets code')).toHaveCount(5);
  await page.getByRole('button', { name: 'Next step', exact: true }).click();
  await expect(page.getByText(/2 \/ \d+ steps/)).toBeVisible();
  await page.screenshot({ path: `test-results/playground-${isMobile ? 'mobile' : 'desktop'}.png`, fullPage: true });

  async function navigate(name: string) {
    if (isMobile) await page.getByRole('button', { name: 'Open navigation', exact: true }).click();
    await page.getByRole('navigation', { name: 'Main navigation' }).getByRole('button', { name, exact: true }).click();
  }
  await navigate('Live comparison');
  await page.getByRole('button', { name: 'Adverse near match', exact: true }).click();
  await page.getByRole('button', { name: 'Run comparison', exact: true }).click();
  await expect(page.getByText(/was fastest in this run/)).toBeVisible();
  await expect(page.locator('.results-table .validation:visible')).toHaveCount(3);
  await page.screenshot({ path: `test-results/comparison-${isMobile ? 'mobile' : 'desktop'}.png`, fullPage: true });

  await navigate('Experiment explorer');
  await expect(page.getByText('Original raw measurements', { exact: true })).toBeVisible();
  if (process.env.EXPECTED_API_ORIGIN) {
    const csvLink = page.getByRole('link', { name: 'Download CSV' });
    await expect(csvLink).toHaveAttribute('href', `${process.env.EXPECTED_API_ORIGIN}/api/experiments/download/timing`);
    const downloaded = page.waitForEvent('download');
    await csvLink.click();
    expect((await downloaded).suggestedFilename()).toBe('raw_timing_results.csv');
  }
  await expect(page.locator('.results-table tbody tr:visible')).toHaveCount(15);
  await page.getByRole('button', { name: 'Hash collisions', exact: true }).click();
  await expect(page.getByText('Smaller moduli create more hash candidates')).toBeVisible();
  await page.getByRole('button', { name: 'Memory usage', exact: true }).click();
  await expect(page.getByText(/773.4 KiB/)).toBeVisible();

  await navigate('Server-log case study');
  await page.getByRole('button', { name: 'Search server log', exact: true }).click();
  await expect(page.getByText('All selected algorithms agree with the planted positions')).toBeVisible();
  await expect(page.locator('.log-view .log-line')).toHaveCount(12);
  await expect(page.locator('.log-view .line-number').first()).toHaveText('104');
  await page.screenshot({ path: `test-results/case-study-${isMobile ? 'mobile' : 'desktop'}.png`, fullPage: true });
  expect(errors).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1)).toBe(true);
});
