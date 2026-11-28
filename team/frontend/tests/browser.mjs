import { chromium } from "playwright-core";
import assert from "node:assert/strict";

const browser = await chromium.launch({
  executablePath: process.env.SPECTHREAD_TEAM_CHROME,
  headless: true,
});
try {
  const page = await browser.newPage({ ignoreHTTPSErrors: true, viewport: { width: 1460, height: 980 }, deviceScaleFactor: 1 });
  await page.goto(process.argv[2]);
  await page.getByRole("textbox", { name: "아이디" }).fill("pm");
  await page.getByLabel("비밀번호").fill("temporary-test-password");
  await page.getByRole("button", { name: "로그인" }).click();
  const actor = page.getByRole("button", { name: /한별.*오늘 1건/ });
  await actor.waitFor();
  const before = await actor.evaluate((element) => getComputedStyle(element).transform);
  await page.waitForFunction((transform) => getComputedStyle(document.querySelector(".actor")).transform !== transform, before);
  await page.screenshot({ path: process.env.SPECTHREAD_TEAM_SCREENSHOT });
  await actor.click();
  await page.getByRole("button", { name: "개발자 상세" }).click();
  await page.getByRole("heading", { name: "한별" }).waitFor();
  await page.locator("summary").filter({ hasText: "발행 검증 parser" }).click();
  await page.getByRole("heading", { name: "협업" }).waitFor();
  await page.getByLabel("댓글", { exact: true }).fill("<b>브라우저에서 남긴 검증 댓글</b>");
  await page.getByRole("button", { name: "저장" }).click();
  await page.getByText("<b>브라우저에서 남긴 검증 댓글</b>", { exact: true }).waitFor();
  assert.equal(await page.locator(".entry b").count(), 0);
  assert.equal(await page.getByText(/작업 중|임의 진행률|리뷰 중/).count(), 0);
  await page.setViewportSize({ width: 390, height: 844 });
  const width = await page.evaluate(() => ({ document: document.documentElement.scrollWidth, window: window.innerWidth }));
  assert.ok(width.document <= width.window, JSON.stringify(width));
  console.log("PASS: Chrome sign-in, office movement, developer details, safe comment and mobile layout");
} finally {
  await browser.close();
}
