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
  await page.waitForFunction(() => document.querySelector(".actor")?.dataset.activity === "walk");
  const before = await actor.evaluate((element) => ({
    point: element.style.left + element.style.top, sprite: element.querySelector("canvas").toDataURL(),
  }));
  await page.waitForFunction((initial) => {
    const element = document.querySelector(".actor");
    return element?.dataset.activity === "walk"
      && element.style.left + element.style.top !== initial.point
      && element.querySelector("canvas").toDataURL() !== initial.sprite;
  }, before);
  await page.waitForFunction(() => {
    const actor = document.querySelector('.actor[data-activity="walk"][data-behind-chair]');
    return actor && getComputedStyle(actor.querySelector("canvas")).clipPath !== "none";
  });
  await page.waitForFunction(() => document.querySelector('.actor[data-activity="walk"]:not([data-behind-chair])'));
  if (process.env.SPECTHREAD_TEAM_WALK_SCREENSHOT) {
    await page.screenshot({ path: process.env.SPECTHREAD_TEAM_WALK_SCREENSHOT });
  }
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.waitForFunction(() => document.querySelector(".actor")?.dataset.activity === "type");
  const still = await actor.evaluate((element) => [element.style.left, element.style.top, element.querySelector("canvas").toDataURL()]);
  await page.waitForTimeout(400);
  assert.deepEqual(await actor.evaluate((element) => [element.style.left, element.style.top, element.querySelector("canvas").toDataURL()]), still);
  await page.screenshot({ path: process.env.SPECTHREAD_TEAM_SCREENSHOT });
  await page.getByRole("button", { name: "개발 이력", exact: true }).click();
  await page.getByLabel("개발자 필터", { exact: true }).selectOption({ label: "한별" });
  await page.locator("summary").filter({ hasText: "발행 검증 parser" }).click();
  await page.getByRole("heading", { name: "요청 배경과 요구사항" }).waitFor();
  if (process.env.SPECTHREAD_TEAM_DETAIL_SCREENSHOT) {
    await page.screenshot({ path: process.env.SPECTHREAD_TEAM_DETAIL_SCREENSHOT, fullPage: true });
  }
  await page.getByRole("button", { name: "사무실", exact: true }).click();
  await actor.click();
  await page.getByRole("button", { name: "개발자 상세" }).click();
  await page.getByRole("heading", { name: "한별" }).waitFor();
  await page.locator("summary").filter({ hasText: "발행 검증 parser" }).click();
  await page.getByRole("heading", { name: "요청 배경과 요구사항" }).waitFor();
  await page.getByText("FR-001: 요청 당시 요구사항", { exact: true }).waitFor();
  await page.getByRole("heading", { name: "구현 방식과 결과" }).waitFor();
  await page.getByText("검증된 레코드를 별도로 해석", { exact: true }).waitFor();
  await page.getByRole("heading", { name: "협업" }).waitFor();
  await page.getByLabel("댓글", { exact: true }).fill("<b>브라우저에서 남긴 검증 댓글</b>");
  await page.getByRole("button", { name: "저장", exact: true }).click();
  await page.getByText("<b>브라우저에서 남긴 검증 댓글</b>", { exact: true }).waitFor();
  assert.equal(await page.locator(".entry b").count(), 0);
  assert.equal(await page.getByText(/작업 중|임의 진행률|리뷰 중/).count(), 0);
  await page.getByLabel("팀 표시 닉네임").fill("팀 한별");
  await page.getByRole("button", { name: "닉네임 저장" }).click();
  await page.getByRole("heading", { name: "팀 한별", exact: true }).waitFor();
  await page.getByRole("button", { name: "사무실", exact: true }).click();
  const renamed = page.getByRole("button", { name: /팀 한별.*오늘 1건/ });
  await renamed.click();
  await page.getByRole("button", { name: "개발자 상세" }).click();
  await page.getByLabel("팀 표시 닉네임").fill("");
  await page.getByRole("button", { name: "닉네임 저장" }).click();
  await page.getByRole("heading", { name: "한별", exact: true }).waitFor();
  await page.setViewportSize({ width: 390, height: 844 });
  const width = await page.evaluate(() => ({ document: document.documentElement.scrollWidth, window: window.innerWidth }));
  assert.ok(width.document <= width.window, JSON.stringify(width));
  await page.getByRole("button", { name: "설정", exact: true }).click();
  await page.getByRole("button", { name: "계정과 권한", exact: true }).click();
  await page.getByRole("heading", { name: "프로젝트 접근과 발행 권한" }).waitFor();
  const memberPage = await browser.newPage({ ignoreHTTPSErrors: true });
  await memberPage.emulateMedia({ reducedMotion: "reduce" });
  await memberPage.goto(process.argv[2]);
  await memberPage.getByRole("textbox", { name: "아이디" }).fill("developer");
  await memberPage.getByLabel("비밀번호").fill("temporary-member-password");
  const [loginResponse] = await Promise.all([
    memberPage.waitForResponse((response) => response.url().endsWith("/api/session") && response.request().method() === "POST"),
    memberPage.getByRole("button", { name: "로그인" }).click(),
  ]);
  assert.ok(loginResponse.ok(), "Developer login returned " + loginResponse.status());
  const memberActor = memberPage.getByRole("button", { name: /한별.*오늘 1건/ });
  await memberActor.waitFor();
  const initialAppearance = await memberActor.locator("canvas").evaluate((canvas) => canvas.toDataURL());
  await memberPage.getByRole("button", { name: "설정", exact: true }).click();
  await memberPage.getByRole("button", { name: "캐릭터", exact: true }).click();
  await memberPage.waitForFunction(() => {
    const previews = [...document.querySelectorAll(".appearance-choices canvas")];
    return previews.length === 8 && previews.every((canvas) => {
      const context = canvas.getContext("2d");
      return context.getImageData(0, 0, canvas.width, canvas.height).data.some((value, index) => index % 4 === 3 && value > 240);
    });
  });
  if (process.env.SPECTHREAD_TEAM_CAST_SCREENSHOT) {
    await memberPage.screenshot({ path: process.env.SPECTHREAD_TEAM_CAST_SCREENSHOT });
  }
  await memberPage.getByRole("button", { name: "캐릭터 2", exact: true }).click();
  await memberPage.getByRole("button", { name: "캐릭터 2", pressed: true }).waitFor();
  await memberPage.getByRole("button", { name: "사무실", exact: true }).click();
  await memberPage.waitForFunction((initial) => {
    const canvas = document.querySelector(".actor canvas");
    return canvas && canvas.toDataURL() !== initial && getComputedStyle(canvas).clipPath !== "none";
  }, initialAppearance);
  console.log("PASS: Chrome sign-in, office movement, reduced motion, developer details, safe comments, nickname save and reset, and appearance changes");
} finally {
  await browser.close();
}
