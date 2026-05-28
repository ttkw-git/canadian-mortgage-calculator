import Anthropic from "@anthropic-ai/sdk";
import { readFileSync, writeFileSync } from "fs";
import { execSync } from "child_process";

const client = new Anthropic();

const SOURCES = [
  {
    name: "CMHC mortgage insurance premiums",
    url: "https://www.cmhc-schl.gc.ca/consumers/home-buying/mortgage-loan-insurance-for-consumers/what-are-mortgage-loan-insurance-premiums",
  },
  {
    name: "Government of Canada insured mortgage rules and price cap",
    url: "https://www.canada.ca/en/financial-consumer-agency/services/mortgages/mortgage-insurance.html",
  },
  {
    name: "BC First-Time Home Buyer property transfer tax exemption",
    url: "https://www2.gov.bc.ca/gov/content/taxes/property-taxes/property-transfer-tax/exemptions/first-time-home-buyer",
  },
  {
    name: "Ontario Land Transfer Tax",
    url: "https://www.ontario.ca/page/land-transfer-tax",
  },
  {
    name: "Montreal welcome tax (droits de mutation immobilière)",
    url: "https://montreal.ca/en/articles/transfer-duties-property",
  },
];

async function fetchPage(url) {
  try {
    const res = await fetch(url, {
      headers: { "User-Agent": "Mozilla/5.0 (compatible; RulesCheckBot/1.0)" },
      signal: AbortSignal.timeout(20_000),
    });
    if (!res.ok) return `[HTTP ${res.status} — could not fetch]`;
    const html = await res.text();
    return html
      .replace(/<script[\s\S]*?<\/script>/gi, "")
      .replace(/<style[\s\S]*?<\/style>/gi, "")
      .replace(/<[^>]+>/g, " ")
      .replace(/\s+/g, " ")
      .trim()
      .slice(0, 10_000);
  } catch (err) {
    return `[Fetch failed: ${err.message}]`;
  }
}

async function main() {
  const today = new Date().toISOString().split("T")[0];

  const calculationsCode = readFileSync("web/src/lib/calculations.ts", "utf8");
  const lttCode = readFileSync("web/src/lib/lttRules.ts", "utf8");
  const manifest = JSON.parse(readFileSync("web/public/data/rules-manifest.json", "utf8"));

  console.log("Fetching official source pages...");
  const pages = [];
  for (const source of SOURCES) {
    process.stdout.write(`  ${source.name} ... `);
    const content = await fetchPage(source.url);
    pages.push({ ...source, content });
    console.log(content.startsWith("[") ? "FAILED" : "OK");
  }

  console.log("\nCalling Claude API to compare rules...");
  const message = await client.messages.create({
    model: "claude-sonnet-4-6",
    max_tokens: 4096,
    messages: [
      {
        role: "user",
        content: `You are auditing a Canadian mortgage calculator for outdated hardcoded rules. Today is ${today}.

## Current source code

### web/src/lib/calculations.ts
\`\`\`typescript
${calculationsCode}
\`\`\`

### web/src/lib/lttRules.ts
\`\`\`typescript
${lttCode}
\`\`\`

## Official source pages fetched today

${pages.map((p) => `### ${p.name}\nURL: ${p.url}\n\n${p.content}`).join("\n\n---\n\n")}

## Instructions

Compare the hardcoded values in the source code against the official pages. Look for changes to:
- CMHC premium rates and the insured mortgage price cap
- Stress test qualifying rate floor and buffer
- Land transfer tax brackets for each province
- First-time buyer rebate amounts and eligibility thresholds

Respond with ONLY a JSON object — no markdown fences, no explanation outside the JSON:
{
  "changes_detected": boolean,
  "summary": "2-3 sentence plain English summary of what you found",
  "changes": [
    {
      "description": "human-readable description of what changed",
      "file": "web/src/lib/calculations.ts or web/src/lib/lttRules.ts",
      "find": "exact substring currently in the file",
      "replace": "exact replacement substring",
      "source_name": "which source page confirms this change"
    }
  ],
  "unverified": ["rules that could not be checked because the page failed or was unclear"]
}

Important rules:
- Only include changes you are HIGHLY CONFIDENT about based on clear evidence in the fetched pages
- The "find" value must be an exact substring of the current file — copy it precisely
- Do not guess or suggest speculative changes
- If a page failed to load, add those rules to "unverified" instead`,
      },
    ],
  });

  let report;
  try {
    report = JSON.parse(message.content[0].text);
  } catch {
    console.error("Claude returned non-JSON — full response:");
    console.error(message.content[0].text);
    process.exit(1);
  }

  console.log("\n--- Report ---");
  console.log(report.summary);
  if (report.unverified?.length) {
    console.log("Unverified:", report.unverified.join("; "));
  }

  // New manifest dates (review again in 3 months)
  const reviewAfterDate = new Date();
  reviewAfterDate.setMonth(reviewAfterDate.getMonth() + 3);
  const newManifest = {
    ...manifest,
    lastReviewed: today,
    reviewAfter: reviewAfterDate.toISOString().split("T")[0],
  };

  execSync('git config user.email "41898282+github-actions[bot]@users.noreply.github.com"');
  execSync('git config user.name "github-actions[bot]"');

  if (!report.changes_detected || report.changes.length === 0) {
    // No rule changes — just bump the review dates directly on main
    writeFileSync(
      "web/public/data/rules-manifest.json",
      JSON.stringify(newManifest, null, 2) + "\n",
    );
    execSync("git add web/public/data/rules-manifest.json");
    execSync(
      `git commit -m "chore: rules verified ${today} — no changes, next review ${newManifest.reviewAfter}"`,
    );
    execSync("git push");
    console.log("\nNo changes. Review dates pushed to main.");
    return;
  }

  // Apply changes and open a PR
  console.log(`\n${report.changes.length} change(s) detected. Applying...`);
  const applied = [];
  const failed = [];

  for (const change of report.changes) {
    const content = readFileSync(change.file, "utf8");
    if (content.includes(change.find)) {
      writeFileSync(change.file, content.replace(change.find, change.replace));
      applied.push(change);
      console.log(`  ✓ ${change.description}`);
    } else {
      failed.push(change);
      console.warn(`  ✗ Could not find in ${change.file}: "${change.find}"`);
    }
  }

  writeFileSync(
    "web/public/data/rules-manifest.json",
    JSON.stringify(newManifest, null, 2) + "\n",
  );

  const branch = `rules-check-${today}`;
  execSync(`git checkout -b ${branch}`);
  execSync("git add -A");
  execSync(`git commit -m "chore: automated rules update ${today}"`);
  execSync(`git push origin ${branch}`);

  const lines = [
    `## Automated rules check — ${today}`,
    "",
    report.summary,
    "",
  ];

  if (applied.length > 0) {
    lines.push("### Changes applied automatically", "");
    for (const c of applied) {
      lines.push(`- **${c.description}** in \`${c.file}\` — source: ${c.source_name}`);
    }
    lines.push("");
  }

  if (failed.length > 0) {
    lines.push("### Detected but could not be applied automatically", "");
    for (const c of failed) {
      lines.push(`- **${c.description}** in \`${c.file}\``);
      lines.push(`  - Expected to find: \`${c.find}\``);
      lines.push(`  - Suggested replacement: \`${c.replace}\``);
    }
    lines.push("");
  }

  if (report.unverified?.length > 0) {
    lines.push("### Could not verify (source pages unavailable)", "");
    for (const u of report.unverified) {
      lines.push(`- ${u}`);
    }
    lines.push("");
  }

  lines.push(
    "> This PR was created automatically by the rules-check workflow.",
    "> **Please review all changes carefully before merging** — do not auto-merge financial rule updates.",
  );

  writeFileSync("/tmp/pr-body.md", lines.join("\n"));
  execSync(
    `gh pr create --title "chore: automated rules update ${today}" --body-file /tmp/pr-body.md --base main`,
  );
  console.log("\nPR created.");
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
