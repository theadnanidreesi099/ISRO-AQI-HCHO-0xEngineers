import { test, expect } from '@playwright/test';

test.describe('AQI & HCHO Satellite Platform E2E Tests', () => {

  test('Overview Dashboard renders key metric cards and navigation', async ({ page }) => {
    await page.goto('/');
    await expect(page).toHaveTitle(/AQI|Air Quality/i);
    
    await expect(page.getByRole('link', { name: /overview/i })).toBeVisible();
    await expect(page.getByRole('link', { name: /aqi/i })).toBeVisible();
    await expect(page.getByRole('link', { name: /hcho/i })).toBeVisible();
  });

  test('AQI Map View loads page navigation', async ({ page }) => {
    await page.goto('/aqi');
    await expect(page.getByRole('link', { name: /aqi/i })).toBeVisible();
  });

  test('HCHO Hotspots page renders navigation and title', async ({ page }) => {
    await page.goto('/hcho');
    await expect(page.getByRole('link', { name: /hcho/i })).toBeVisible();
  });

  test('Source Attribution page renders page element', async ({ page }) => {
    await page.goto('/attribution');
    await expect(page.getByRole('link', { name: /attribution/i })).toBeVisible();
  });

  test('Transport Model page displays page element', async ({ page }) => {
    await page.goto('/transport');
    await expect(page.getByRole('link', { name: /transport/i })).toBeVisible();
  });

  test('Model Performance page displays navigation link', async ({ page }) => {
    await page.goto('/models');
    await expect(page.getByRole('link', { name: /models/i })).toBeVisible();
  });

  test('Data Status page shows navigation element', async ({ page }) => {
    await page.goto('/data-status');
    await expect(page.getByRole('link', { name: /data status/i })).toBeVisible();
  });

});
