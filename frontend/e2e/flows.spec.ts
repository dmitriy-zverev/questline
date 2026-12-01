import { expect, test } from "@playwright/test";
import type { Page } from "@playwright/test";

/**
 * The six flows from docs/api-coverage.md. They run against the deployed stack
 * through Caddy, because the refresh cookie only exists behind that route.
 */

const PASSWORD = "e2e-password-123";

function uniqueEmail(): string {
  // .test and .example are rejected by the API's email validator, so this uses a
  // real domain with plus-addressing. Nothing is ever sent to it.
  return `questline.e2e.${Date.now()}.${Math.random().toString(36).slice(2, 8)}@gmail.com`;
}

async function register(page: Page, email: string): Promise<void> {
  await page.goto("/login");
  await page.getByRole("button", { name: "Create an account" }).click();
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page).toHaveURL(/\/today$/);
}

test("F1 register lands on today", async ({ page }) => {
  await register(page, uniqueEmail());
  await expect(page.getByRole("heading", { name: "Nothing is generated yet" })).toBeVisible();
});

test("F2 a wrong password shows an error and stays on login", async ({ page }) => {
  const email = uniqueEmail();

  await page.goto("/login");
  await page.getByRole("button", { name: "Create an account" }).click();
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page).toHaveURL(/\/today$/);

  await page.getByRole("button", { name: "Sign out" }).first().click();
  await expect(page).toHaveURL(/\/login$/);

  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill("definitely-not-the-password");
  await page.getByRole("button", { name: "Sign in" }).click();

  await expect(page.getByRole("alert")).toHaveText(/wrong email or password/i);
  await expect(page).toHaveURL(/\/login$/);
});

test("F3 a reload keeps the session", async ({ page }) => {
  const email = uniqueEmail();
  await register(page, email);

  await page.reload();

  await expect(page).toHaveURL(/\/today$/);
  await expect(page.getByText(email, { exact: false }).filter({ visible: true })).toBeVisible();
});

test("F4 logout sends the person back to login", async ({ page }) => {
  await register(page, uniqueEmail());

  await page.getByRole("button", { name: "Sign out" }).first().click();

  await expect(page).toHaveURL(/\/login$/);
  await page.goto("/today");
  await expect(page).toHaveURL(/\/login$/);
});

test("F5 week is visible but disabled for a signed-in user", async ({ page }) => {
  await register(page, uniqueEmail());

  await page.goto("/week");

  await expect(page.getByRole("heading", { name: "Unlocks with quests" })).toBeVisible();
  const weekTab = page
    .locator('[aria-disabled="true"]', { hasText: "Week" })
    .filter({ visible: true });
  await expect(weekTab).toBeVisible();
});

test("F6 today redirects to login when unauthenticated", async ({ page }) => {
  await page.goto("/today");

  await expect(page).toHaveURL(/\/login$/);
  await expect(page.getByRole("button", { name: "Sign in" })).toBeVisible();
});
