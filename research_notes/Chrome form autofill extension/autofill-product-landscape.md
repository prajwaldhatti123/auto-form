# Job-Application Autofill and General Form-Filling Product Landscape (2026)

Scope: competitive and prior-art research for a Chrome/Chromium form-filling extension plus companion app that is privacy-first, extensible across domains, keeps the user in control of submission, and starts with job applications (multiple resumes, cover letters, preferences, personal details) before expanding to admissions and other complex forms. Research date: December 2026; all pages were read on 20–21 Dec 2026 unless the source itself states another date. Prices are public list prices at read time in USD unless stated; several vendors show region-dependent or conflicting prices, flagged below. "Vendor claim" marks unverified marketing; "secondary" marks a third-party report not confirmed on the vendor's own page.

---

## 1. Executive Takeaways

- **The job-autofill market has split into two opposite products.** Free "Copilot-style" autofill that fills a form and leaves submission to the user (Simplify, JobWizard, Careerflow, Rezi, Huntr) versus paid "auto-apply" that submits without review (Simplify Autopilot, LoopCV, JobCopilot, LazyApply, Tsenta, Baela, Resumly). Autofill itself is priced at **$0** as an acquisition wedge; the money is in AI document tailoring, saved answers, auto-apply volume, and done-for-you services.
- **Simplify is the category leader** by distribution and pricing clarity: free unlimited Copilot autofill on 100+ ATS/boards, Simplify+ from $19.99/week, and 100 weekly Autopilot auto-submit credits. It also shipped official MCP/plugin integrations into Claude, ChatGPT, Codex, Grok and Gemini (Nov 2026), a new distribution channel none of the pure autofill peers has matched.
- **Review-before-submit is a product choice, not a technical limit.** JobWizard states plainly that it "never submits an application for you and does not mass-apply"; Simplify, Careerflow, Rezi, Huntr and EarnBetter position the same way for their headline autofill, while putting auto-submit behind a separate paid tier.
- **Privacy-first is an unclaimed position at scale.** Every commercial leader requires an account and a cloud-synced profile; no reviewed public page describes a local-only mode. The privacy-first/local-first entrants found are tiny: Happlied (19 users, Chrome Web Store, Dec 2026), OpenJobAutofill (133 GitHub stars, Chinese-language, local profile, optional BYOK AI that sends only field labels), and kalinplus/auto-filler (42 stars, local IndexedDB storage, BYOK). The niche exists, is validated by multiple fast followers, and has no scaled owner.
- **Platform rules are tightening against automation, not against assisted filling.** LinkedIn's help center bans unauthorized browsers/plug-ins or AI agents that automate activity on members' behalf (authorized OAuth API tools are allowed); Indeed's ToS (updated Sep 29, 2026) bans bots/scripts/AI agents to apply unless authorized. Products that auto-submit through a user's logged-in browser session (LoopCV's extension, LazyApply, Tsenta's cloud agent) carry account-restriction risk that assistive autofill does not.
- **Employers and job boards are in a visible backlash cycle.** A Greenhouse report (Nov 19, 2026) says 90% of U.S. employers believe they turned away real candidates because AI has flooded applications, and 86% changed their hiring process. The story went viral on Reddit (2,319 points) alongside the Greenhouse CEO's remark about candidates paying $20 to mass-apply. This is the reputational context any new entrant is entering.
- **Chrome and the AI assistants are eating the shallow end of general form filling.** Chrome's native autofill now includes cloud "smarter form understanding" (on by default) and Gemini-powered "enhanced autofill" from Gmail data in the US; Claude in Chrome went GA on paid plans (Aug 26, 2026) and fills forms autonomously with a safety classifier; Gemini in Chrome auto-browse fills forms in the US and India. None of these is job-application-aware (no resume variants, no answer bank, no ATS coverage map, no application tracker).
- **General-purpose form-filling tools have not held the middle.** Magical, the best-known general text-expander/autofill browser tool of 2020–2023, has fully pivoted to healthcare back-office AI agents; Text Blaze survives as a snippet-expansion tool (800K+ users) rather than a structured-profile autofill product. The space between "dumb browser autofill" and "agent that clicks around" is largely open.
- **Open source proves the need but is high-maintenance.** AIHawk (32.9K stars) relaunched in Nov 2026 as an explicit human-in-the-loop, plugin-per-ATS design after years of ban reports; its gravity shows what developers want (local control, selectable job list, final human submit) and what breaks (site churn, login walls, error rates on Workday).
- **White space for the target product:** a local-first/exportable profile with per-field provenance and confidence, a reusable answer bank that learns from corrections, review-before-submit with an audit trail, and one engine that spans job applications and arbitrary multi-step forms (admissions, benefits, intake) — plus optional agent/MCP interoperability. Table stakes are listed in section 11.

---

## 2. Summary Comparison Table: Job-Application Autofill and Adjacent Products

"Submits?" distinguishes autofill-only (user clicks submit) from auto-apply (tool submits). Prices are as displayed in Dec 2026; sources and caveats follow each product in sections 3–4.

| Product | URL | Mechanism / submits? | Coverage | Price (Dec 2026) | Notable signal |
|---|---|---|---|---|---|
| Simplify | https://simplify.jobs/ | Free Copilot autofills, user reviews/submits; Simplify+ Autopilot submits without review | Workday, Greenhouse, Lever, iCIMS, Taleo, SmartRecruiters; "100+ boards and portals" (secondary) | Free Copilot; Simplify+ $19.99/wk, $39.99/mo, $89.99/3mo; 100 Autopilot credits/wk | Category leader; 500K ext. users (vendor guide); MCP/plugins in Claude, ChatGPT, Codex, Grok, Gemini |
| JobWizard | https://jobwizard.ai/ | Autofill across text/dropdown/checkbox/custom questions; "never submits" | 20+ ATS named; "500+" (CWS) / "1000+" (site) claimed | Free 30 autofills/wk; Plus $19.99/30d; Pro $39.99/30d (200/wk; unlimited) | Explicitly anti-mass-apply; 10K CWS users (vendor guide) |
| Jobright | https://jobright.ai/ | "Apply with Autofill"; human submits; Agent page promotes auto-apply (availability unclear) | Job feed + Chrome ext. | Free 4 autofills/day; Turbo not published; third-party reads conflict ($29.99/mo vs $17.99/wk–$39.99/mo) | 300K CWS users (vendor guide); pricing opacity |
| Teal (+ Ramped) | https://www.tealhq.com/pricing | Tracker + resume builder; extension bookmarks jobs; autofill status contested; no submit | n/a | Free; Teal+ $13/wk, $29/mo, $79/quarter | Acquired Ramped (Dec 11, 2025) for auto-apply tech; not visibly shipped by late 2026 |
| Careerflow | https://www.careerflow.ai/autofill | Autofill then user reviews and submits | Greenhouse, Workday, Lever | Free tier; paid AI career tools | Lists in "never submits" set (secondary, Nov 2026) |
| Huntr | https://huntr.co/pricing | Job Clipper extension autofills; user submits; tracker for 100 jobs free | n/a | Free; Pro $40/mo, $30/mo quarterly, $26.66/mo semiannual | Unlimited autofill on free plan |
| Rezi | https://www.rezi.ai/rezi-chrome-extension | Autofill, free with no limits (vendor) | n/a | Free | CWS 4.1/18, 3K users, updated Nov 12, 2026 |
| EarnBetter | https://chromewebstore.google.com/detail/earnbetter-ai-autofill-fo/dipmddknpfmlbdladkhofaimddikfdmc | Free autofill + unlimited AI resume/cover letter docs | n/a | Free | CWS 4.0/24; 4.8 Trustpilot (vendor claim) |
| JobCopilot | https://jobcopilot.com/pricing/ | Auto-apply or save-for-review (user choice) | Job boards + ATS | No free plan; "starting" $0.93–$1.05/day, full price after signup | 20 auto-apps/day Premium, 50 Elite; refunds only for technical faults in 7 days |
| LoopCV | https://loopcv.pro/pricing/ | Cloud auto-fill + auto-submit forms; extension bulk-applies for logged-in boards | 20 boards incl. LinkedIn, Indeed, Dice, Reed, StepStone, GulfTalent | Free 10 apps/mo; paid ~$19.99–$89.99/mo (annual discount reported; sources disagree) | Premium adds AI answers to screening questions; ext. in beta, 3.4/5 (22), 30K users (secondary) |
| LazyApply | https://lazyapply.com/ | Auto-apply (mass) | LinkedIn, Indeed, ZipRecruiter (vendor claim) | Subscription; Trustpilot complaints on refunds/Gmail-only restriction | Trustpilot 2.1/5 (110 reviews; 58% 1-star) |
| Tsenta | https://tsenta.com/pricing | Cloud agent submits on employer systems; user picks roles (or Auto Apply on Power) | 300K+ company career pages | 25 free; $19/600, $39/1,500, $99/4,500 applications per 30-day cycle | Web/iOS/Android/extension/iMessage/WhatsApp/MCP; explicitly volume-priced |
| Resumly | https://www.resumly.ai/ | Cloud auto-apply; vendor claims reCAPTCHA and email-code handling | Supported ATS, expanding | Free 10/mo; paid tiers up to 1,800/mo | Vendor/competitor claims, not verified |
| Baela | https://baela.ai/ | Swipe + auto-apply with tailored resume | 50,000+ career pages (vendor claim) | Standard $24.99/mo, Pro $34.99/mo, Max $44.99/mo | Adjacent entrant; vendor claims |
| JobsAICopilot | https://jobsaicopilot.com/ | Auto-apply | n/a | Not captured | Also publishes multi-tool comparison tables (secondary) |
| Kickresume | https://www.kickresume.com/en/pricing/ | Resume builder, tailoring, ATS checker, tracker; no autofill; CWS extension is a 2024 cover-letter tool only | n/a | Free; Premium $24/mo, $54/quarter, $96/year ($8/mo yearly per vendor) | Not an autofill player; useful contrast |

General form-filling and browser-native tools are compared in sections 5–6.

---

## 3. Job-Application Autofill and Tracker Products

### Takeaway
Commercial autofill is a free feature bundled into job-search suites to sell AI writing, tracking, and volume auto-apply. Coverage claims and "never submit" commitments are actively used as differentiation, and user reviews reward honesty about limits. Complaints concentrate on pricing opacity, subscription/refund practices, extension breakage, and support.

### Cited Findings

**Simplify**
- Free Copilot "Autofill supported application fields and review before manual submission"; Resume Builder and Tracker also free; Simplify+ adds AI resume tailoring, cover letters, question answers, AI email drafts, referrals, analytics, and Autopilot — [Simplify+ help page](https://help.simplify.jobs/articles/5623502-whats-included-in-simplify-features-and-pricing) (updated ~Dec 12, 2026)
- Standard web plans: 1 week $19.99, 1 month $39.99, 3 months $89.99; renewing; some new subscribers offered a 3-day trial for $2.97 with 20 Autopilot credits; the 100 weekly credits start after first full payment — [Simplify+ help page](https://help.simplify.jobs/articles/5623502-whats-included-in-simplify-features-and-pricing)
- Autopilot "fills and submits after you choose the job and preparation options, without a review step"; 1 credit per successfully submitted application (including document preparation); failed or cancelled runs cost no credit; credits do not roll over; free users can earn 5 next-day credits by viewing 5 daily matches — [Simplify+ help page](https://help.simplify.jobs/articles/5623502-whats-included-in-simplify-features-and-pricing)
- Simplify is available inside ChatGPT, Claude, Codex, Grok and Gemini via MCP/plugins: free tier capped at 25 job searches, 40 job details and 70 actions per day; Simplify+ removes daily limits — [Simplify+ help page](https://help.simplify.jobs/articles/5623502-whats-included-in-simplify-features-and-pricing)
- Chrome extension has ~500K users and 4.8/5 from 3.9K ratings, with Copilot autofill "unlimited" on the free plan (vendor guide, updated Dec 16, 2026) — [Cover Me guide](https://www.cover-me.dev/guides/best-chrome-extensions-for-job-applications)
- Copilot covers "100+ boards and portals, including Workday, Greenhouse, iCIMS, Taleo, Lever and SmartRecruiters"; Autopilot is "20 credits a week" per a competitor comparison dated Nov 14, 2026, which conflicts with Simplify's own help page figure of 100 — [Baela comparison](https://baela.ai/compare/kickresume-vs-simplify/) (third-party; trust the vendor help page)
- Simplify also runs an iOS app with Safari autofill and a Claude/ChatGPT connector; free Copilot autofill plus a free tracker is the acquisition engine for Simplify+ — [Simplify+ help page](https://help.simplify.jobs/articles/5623502-whats-included-in-simplify-features-and-pricing)

**JobWizard**
- Free plan: 30 autofills/week (basic profile questions), 30 "Answer it"/week (open-ended questions, shared weekly count), 30 cover letters, 30 resume retouches, 10 referral searches/week, plus always-free JD match score and kanban tracker; Plus $19.99/30 days (200/week) and Pro $39.99/30 days (unlimited); passes are one-time payments that auto-downgrade to Free, no renewal — [JobWizard pricing](https://jobwizard.ai/pricing) (vendor, checked Dec 21, 2026)
- "JobWizard never submits an application for you and does not mass-apply… You review every field, then submit" — [JobWizard Chrome Web Store listing](https://chromewebstore.google.com/detail/jobwizard-ai-job-applicat/kbhgdbfkbgkokgkkdhnnlmkhnokjmfib)
- Coverage claims vary by surface: "20+ ATS supported" and "supports 1000+ platforms" on the marketing home page; "Workday, Greenhouse, Lever and 500+ job sites" on the CWS listing; named sites include LinkedIn, Greenhouse, Lever, Workday, Workable, Ashby, SmartRecruiters — [JobWizard](https://jobwizard.ai/); [JobWizard CWS](https://chromewebstore.google.com/detail/jobwizard-ai-job-applicat/kbhgdbfkbgkokgkkdhnnlmkhnokjmfib)
- Earlier third-party review (Aug 31, 2026) reported 10K CWS users and 4.4/138, pricing $6.99/7 days and $17.99/mo — [Cover Me guide](https://www.cover-me.dev/guides/best-chrome-extensions-for-job-applications) (vendor guide; prices now differ from vendor page)

**Jobright**
- Free plan includes 4 autofills/day with human-clicked submission; Turbo subscription pricing is not shown on the site (pricing URL returns 404) and third-party reads conflict: $17.99/wk and $39.99/mo observed Aug 31, 2026; $29.99/mo reported Nov 10, 2026 — [Sprad review](https://sprad.io/blog/jobright-review); [Kickresume comparison](https://www.kickresume.com/en/blog/best-ai-resume-tailoring-tools/)
- Chrome extension ~300K users, 5.0 from 446 ratings (vendor guide, Dec 16, 2026); "Agent" auto-apply page exists but the comparison site notes it does not state whether it is available — [Cover Me guide](https://www.cover-me.dev/guides/best-chrome-extensions-for-job-applications); [JobsAICopilot 25-tool table](https://jobsaicopilot.com/ai-job-application-tools-compared/) (secondary, updated Dec 1, 2026)
- "Apply with Autofill" keeps the user as submitter; job matching comes from Jobright's own feed, not arbitrary job pages — [Jobity review](https://www.jobity.io/blog/jobright-review) (secondary)

**Teal and Ramped**
- Free tier: unlimited job tracking and resume downloads; Teal+ $13/week, $29/month, $79/quarter — [Teal pricing](https://www.tealhq.com/pricing); [tracker comparison](https://vinayakapoor.com/free-job-application-tracker/) (secondary, Oct 2026)
- Acquired Ramped (Dec 11, 2025); Ramped had 400K job seekers and brought Autopilot auto-apply technology; Teal had 4M professionals; integration was described as "over the coming months" — [BusinessWire](https://www.businesswire.com/news/home/20251211855070/en/Ramped-Careers-Announces-Sale-to-Teal-Expanding-Its-AI-Powered-Job-Search-Platform-Into-Automated-Applications)
- Autofill status is contested as of late 2026: one tracker comparison says Teal's extension "bookmarks jobs and autofills forms" (Oct 14, 2026), while JobsAICopilot's table (Nov 30, 2026) classifies Teal as not filling or submitting and no shipped Ramped auto-apply was found — [tracker comparison](https://vinayakapoor.com/free-job-application-tracker/); [JobsAICopilot](https://jobsaicopilot.com/ai-job-application-tools-compared/)
- Treat Teal today as an application tracker and resume builder with at most light bookmark/autofill assist, and no verified auto-apply.

**Careerflow**
- Autofill extension on Greenhouse, Workday and Lever; the user reviews autofilled info and clicks submit; the company says profile data is stored encrypted — [Careerflow autofill](https://www.careerflow.ai/autofill)
- Classified among tools that never submit (secondary, Nov 30, 2026) — [JobsAICopilot](https://jobsaicopilot.com/ai-job-application-tools-compared/)

**Huntr**
- Free plan tracks up to 100 jobs and 100 document uploads and includes unlimited application autofills; Pro $40/month, $30/month billed quarterly, $26.66/month billed semiannually — [Huntr pricing](https://huntr.co/pricing); [tracker comparison](https://vinayakapoor.com/free-job-application-tracker/) (secondary)
- Extension is called Job Clipper and autofills in one click; Huntr never submits — [tracker comparison](https://vinayakapoor.com/free-job-application-tracker/); [JobsAICopilot](https://jobsaicopilot.com/ai-job-application-tools-compared/)

**Rezi**
- Autofill is free forever with no limits (vendor); Chrome extension 4.1/5 from 18 ratings, 3K users, updated Nov 12, 2026 — [Rezi autofill page](https://www.rezi.ai/rezi-chrome-extension); [Rezi CWS listing](https://chromewebstore.google.com/detail/rezi-ai-autofill-job-appl/jkcdmgcaamddgioenedkdhbegbaokcek)

**EarnBetter**
- Free Chrome extension "autofills job applications in a single click" and generates unlimited AI resumes and cover letters; 4.0 from 24 CWS ratings; Trustpilot 4.8 and "3M AI resumes" are vendor claims — [EarnBetter CWS listing](https://chromewebstore.google.com/detail/earnbetter-ai-autofill-fo/dipmddknpfmlbdladkhofaimddikfdmc); [Cover Me guide](https://www.cover-me.dev/guides/best-chrome-extensions-for-job-applications) (vendor guide)

**Kickresume (adjacent, not an autofill product)**
- Resume/cover-letter builder, AI tailoring, ATS checker and tracker; "does not apply"; pricing Free, Premium $24/month, $54/quarter, $96/year ($8/month billed yearly per vendor) — [Kickresume pricing](https://www.kickresume.com/en/pricing/); [JobsAICopilot review](https://jobsaicopilot.com/kickresume-review/)
- Its only Chrome extension is an AI Cover Letter Generator (3.7/18, 6K users, last updated Jan 16, 2024, with 2024 reviews reporting the widget did not appear); no current autofill extension was verifiable — [Kickresume CWS listing](https://chromewebstore.google.com/detail/ai-cover-letter-generator/khgnimehiiohfhdjbailflcfgjjlgamo); [Resumly comparison](https://www.resumly.ai/compare/resumly-vs-kickresume) (competitor)
- A Kickresume blog sentence claiming "the extension fills in the application" is not corroborated on Kickresume's own product pages and likely refers to a different tool in its roundup — [Kickresume blog](https://www.kickresume.com/en/blog/best-ai-resume-tailoring-tools/)

---

## 4. Auto-Apply and Adjacent Volume Tools

### Takeaway
Auto-apply products increasingly sell "applications" as a metered commodity (credits, per-30-day allowances, per-day prices) and route around login walls with browser-extension sessions (LoopCV) or cloud agents on company career sites (Tsenta, Resumly, Baela). Quality and honesty problems cluster here: LazyApply has a 2.1/5 Trustpilot rating; refund policies at JobCopilot exclude change of mind; competitors and review sites are the main sources of comparable data and are themselves selling auto-apply tools.

### Cited Findings

**LoopCV**
- The extension, "Loopcv Apply Tool", bulk-applies to matches on LinkedIn, Indeed, Dice, Reed, StepStone and GulfTalent using the user's logged-in browser session; the user must already be logged into those sites and have a CV uploaded there; "the extension is included on every plan" and supports a Questions tab that gathers screening questions and refills answers after the user edits them — [LoopCV knowledge base](https://loopcv.freshdesk.com/support/solutions/articles/103000399849-knowledge-base); [LoopCV article](https://loopcv.freshdesk.com/support/solutions/articles/103000280258)
- Auto-fill application forms can fill and submit on supported sites; Premium adds AI Answering of screening questions from the CV, profile and previously answered questions — [LoopCV knowledge base](https://loopcv.freshdesk.com/support/solutions/articles/103000399849-knowledge-base)
- Prices conflict across sources and currencies: free plan (10 applications/emails per month, 3 boards, extension); third-party reads at Dec 20, 2026 list Standard $19.99/month ($8/month billed annually), Premium $59.99/month ($24 annual), Done For You $89.99/month ($36 annual) — [PulseSignal](https://getpulsesignal.com/pricing/loopcv) — while an Oct 28, 2026 competitor review reports euro monthly prices €8.99/€29.99/€87.99 with 3-month billing only and no annual plan — [FastApply review](https://blog.fastapply.co/fastapply-vs-loopcv-review-and-comparison-2026) (competitor, secondary)
- Extension listing Oct 28, 2026: 3.4/5 from 22 ratings, 30,000 users, updated Oct 2, 2026, and copy stating the plugin "is currently in beta testing mode" — [FastApply review](https://blog.fastapply.co/fastapply-vs-loopcv-review-and-comparison-2026) (secondary)

**JobCopilot**
- No free plan; pricing shown as per-day starting rates ($0.93/day Premium, $1.05/day Elite) with the real price revealed after signup; up to 20 auto-applications/day on Premium and 50/day on Elite; the user chooses auto-apply or save-for-review; refunds only for technical issues within the first 7 days — [JobCopilot pricing](https://jobcopilot.com/pricing/); [JobApplicationToolReviews](https://jobapplicationtoolreviews.com/reviews/jobcopilot/)

**LazyApply**
- Trustpilot 2.1/5 from 110 reviews, 58% one-star; complaints include unreachable support, undisclosed Gmail-only restriction, and refund/fraud accusations — [Trustpilot](https://www.trustpilot.com/review/lazyapply.com)
- Secondary reviews cite mass-apply complaints and account restrictions; avoid treating vendor coverage claims as verified — [Cover Me guide](https://www.cover-me.dev/guides/best-chrome-extensions-for-job-applications)

**Tsenta**
- 25 free applications (one-time, no card), then Starter $19/month for 600 applications per 30-day cycle, Pro $39/1,500, Power $99/4,500; only successful submissions count; Auto Apply (no per-role approval, within filters and a daily cap) is exclusive to Power; includes resume optimization, cover letters, tracker, reply monitoring, plus web, iOS, Android, Chrome extension, iMessage, WhatsApp and an MCP server — [Tsenta pricing](https://tsenta.com/pricing) (vendor page; claims unverified)
- Runs in the cloud against employers' own application systems and watches 300K+ career pages; claims to fill and submit directly rather than autofill-and-leave — [Tsenta help](https://help.tsenta.com/)
- Its own comparison (Oct 30, 2026) states Simplify's free Copilot fills but does not submit, LoopCV's free plan sends up to 10/month, Teal and Huntr are trackers that do not submit — [Tsenta pricing](https://tsenta.com/pricing) (competitor; consistent with other sources)

**Other volume auto-apply entrants (vendor/competitor claims, not independently verified)**
- Resumly: cloud auto-apply that "fills every field, answers screening questions, solves reCAPTCHA, handles email verification codes, and captures the confirmation page"; 10 free auto-applies then 360/900/1,800 per month on paid tiers — [Resumly vs Kickresume](https://www.resumly.ai/compare/resumly-vs-kickresume) (competitor-owned comparison, Aug 31, 2026)
- Baela: swipe-to-apply and auto-apply on 50,000+ career pages; Standard $24.99/month, Pro $34.99/month, Max $44.99/month; 250/500/750 applications per month — [Baela vs Kickresume/Simplify](https://baela.ai/compare/kickresume-vs-simplify/) (vendor, Nov 12, 2026)
- JobsAICopilot: review site and auto-apply vendor; its 25-tool table splits tools into autofill-only (Simplify Copilot, JobWizard, Careerflow, Enhancv) and auto-apply (JobsAICopilot, LoopCV, JobCopilot, Tsenta) — [JobsAICopilot table](https://jobsaicopilot.com/ai-job-application-tools-compared/) (updated Dec 1, 2026)

---

## 5. General Form Fillers and Browser-Native Form Filling

### Takeaway
The general-purpose "smart form filler" category has hollowed out: the most famous independent tool (Magical) exited to healthcare AI, Text Blaze is snippet/template expansion rather than profile-based autofill, and Chrome itself now does cloud-assisted and Gemini-assisted form filling. The remaining generic tools are programmer-oriented snippet/rule tools or small LLM-byok hobby extensions. Chrome's own baseline is increasingly cloud-dependent, which validates a local-first, cross-domain alternative but also means basic field filling is becoming free.

### Cited Findings

**Chrome built-in autofill**
- Chrome autofills names, emails, addresses, passwords and payment details from saved info and the Google Account; saved data can live on-device or in the Google Account, per category (passwords, payments, contact info, identity docs, travel) — [Chrome Help: Fill out forms automatically](https://support.google.com/chrome/answer/142893)
- "Smarter form understanding" sends the content URLs of visited pages to a private space in Google's cloud so Chrome can fill complex forms faster; it is **on by default** and requires being signed in to Chrome — [Chrome Help](https://support.google.com/chrome/answer/142893)
- "Enhanced autofill" (Gemini in Chrome, US, 18+, opted into Gemini Personal Intelligence) suggests values pulled from Gmail (flights, vehicles, orders) marked with the Gemini spark and linking back to the source email; suggestions from Gmail cannot be edited in Chrome — [Chrome Help](https://support.google.com/chrome/answer/142893)
- Sensitive PII is partially hidden and requires device re-authentication (biometric/PIN) before filling; re-authentication is on by default — [Chrome Help](https://support.google.com/chrome/answer/142893)
- Implication: Chrome covers standard identity/payment fields and is moving toward semantic form understanding, but has no concept of resumes, job-history blocks, answer banks, per-application resume variants, or ATS-specific multi-page forms.

**Magical**
- The current site is entirely healthcare back-office AI agents (prior authorization, referrals, benefits verification, revenue cycle); no trace of the former text-expander/autofill browser tool — [getmagical.com](https://www.getmagical.com/)
- Company background: founded 2020, ~$41M raised, ~112 employees — [AdamGTM brand profile](https://adamgtm.com/brand/magical/) (secondary)
- Lesson: standalone general form filling was not a durable business; a focused vertical workflow with enterprise buyers was.

**Text Blaze**
- Chrome extension for text snippets/templates with 800K+ users and 1,900+ Chrome Web Store reviews; includes "AI Blaze" and Windows/Mac apps; a free tier exists — [blaze.today](https://blaze.today/)
- It is a snippet-expansion productivity tool, not a structured-profile or entity-aware autofill system; no job-application answer bank or resume-variant support was found.

**Open-source general form fillers** (details in section 7)
- form-o-fill: rule-based, programmable JavaScript fill rules (93 stars, MIT, dormant since 2020) — [form-o-fill](https://github.com/form-o-fill/form-o-fill-chrome-extension)
- kalinplus/auto-filler ("秒填鸭"): LLM semantic matching, local storage, confidence scores, certificate-material library and PDF merging (42 stars, Apache-2.0, updated Sep 2026) — [kalinplus/auto-filler](https://github.com/kalinplus/auto-filler)

---

## 6. Agentic Browsers and AI Assistants (2026 State)

### Takeaway
The browser-agent field consolidated sharply during 2026: OpenAI retired agent mode and Atlas, Microsoft retired "Copilot Mode" as a named mode, and MultiOn's browser API disappeared, leaving Claude in Chrome, Gemini in Chrome, Perplexity Comet and Copilot in Edge as the durable general-purpose form-filling agents. They are cloud-LLM, paid (Claude, Gemini, Edge) or browser-locked (Comet), safety-classifier-driven, and generic — complements and threats, not job-application competitors.

### Cited Findings

**Claude in Chrome**
- Generally available Aug 26, 2026 on every paid Claude plan (Pro, Max, Ultra, Team, Enterprise); can read pages, click, type, navigate and fill out forms using existing logins; can take actions autonomously with a safety classifier validating each action, or require per-action approval — [Anthropic: Claude in Chrome GA](https://claude.com/resources/articles/claude-in-chrome-generally-available); [Claude in Chrome product page](https://claude.com/claude-in-chrome)
- Availability and behavior confirmed in the help center (side panel, Cowork, Claude Code; "Automatically approve" default in the side panel; secure sign-in form; not on other Chromium browsers or mobile) — [Claude Help Center](https://support.claude.com/en/articles/12012173-get-started-with-claude-in-chrome) (updated Dec 18, 2026)
- Prompt-injection robustness, per Anthropic: attacks that reached the model succeeded 17.6% against Opus 4.5 and 3.8% against Opus 5 before safeguards; with probes plus safety classifier, no attacks succeeded against Sonnet 5 or Opus 5 and 0.3% against Fable 5 — [Anthropic GA post](https://claude.com/resources/articles/claude-in-chrome-generally-available) (vendor eval)
- Agentic browser automation is explicitly framed as risky; page content can hide instructions in form fields; users are told to avoid banking, health records and credentials — [Claude in Chrome product page](https://claude.com/claude-in-chrome)

**Gemini in Chrome auto browse**
- Auto browse fills forms and completes multi-step tasks on the user's behalf; available in the US and India to 18+ Google AI Pro/Plus/Ultra subscribers signed in with a personal Google Account; pauses for sensitive confirmations — [Google Chrome Help: auto browse](https://support.google.com/chrome/answer/16821166)
- Earlier 2026 reporting (secondary, from search snippets) put launch in the US on Jan 28, 2026, Android expansion Aug 18, 2026, and task caps of 20 tasks/day for Pro and 200/day for Ultra; verify before quoting these figures — [Chrome Help](https://support.google.com/chrome/answer/16821166)

**Perplexity Comet**
- Remains a standalone agentic browser, free, on Windows, macOS, Android and iOS; early-2026 comparisons pitted it against ChatGPT Atlas and Edge Copilot Mode, both of which have since been retired — [Pandromeda comparison](https://pandromeda.com/software/chatgpt-atlas-vs-perplexity-comet-vs-edge-copilot-mode-compared) (secondary)

**OpenAI / ChatGPT**
- ChatGPT "agent mode" is discontinued and replaced by Work tools and a cloud browser inside ChatGPT — [OpenAI Help: agentic tools in ChatGPT](https://help.openai.com/en/articles/20001275-agentic-tools-in-chatgpt)
- ChatGPT Atlas (launched Oct 2025) was discontinued Aug 9, 2026; agentic browsing moved into the ChatGPT desktop app and the ChatGPT Chrome extension — [Pandromeda comparison](https://pandromeda.com/software/chatgpt-atlas-vs-perplexity-comet-vs-edge-copilot-mode-compared) (secondary)

**Microsoft Edge**
- "Copilot Mode" was retired as a named mode on May 13, 2026 and is now "Copilot in Edge"; "Browse with Copilot" requires Microsoft 365 Premium and is US-only — [Pandromeda comparison](https://pandromeda.com/software/chatgpt-atlas-vs-perplexity-comet-vs-edge-copilot-mode-compared) (secondary)

**MultiOn**
- multion.ai now redirects to AGI, Inc. (a phone/computer-action AI company); its browser API is no longer on sale and status.multion.ai lists services down — [MultiOn status](https://status.multion.ai/); [Hokai alternatives guide](https://hokai.io/guides/multion-alternatives-2026) (secondary)

**Platform-native "authorized agent" moves**
- LinkedIn launched LinkedIn Hiring Pro inside Claude (and "coming soon" to Copilot) on Oct 21, 2026: employers draft and publish a free job listing from Claude, with OAuth sign-in and explicit confirmation before posting; it is employer-side only and explicitly does not manage applicants — [LinkedIn newsroom](https://news.linkedin.com/2026/making-it-easier-for-small-businesses-to-hire-on-linkedin); [Claude plugin listing](https://claude.com/marketplace/plugins/linkedin-hiring-pro) (listed Oct 2026)
- This matters as a precedent: platforms will permit agents through sanctioned APIs where they control the workflow, while continuing to prohibit unofficial browser automation (section 8).

---

## 7. Open-Source Prior Art

### Takeaway
Open source splits into (a) high-visibility job auto-apply agents with tens of thousands of stars that constantly fight site changes and account bans, and (b) tiny generic form-filling extensions. The most recent designs (AIHawk v1.0, OpenJobAutofill, kalinplus/auto-filler) converge on exactly the target product's principles — local or BYOK AI processing, visible per-field results, a mandatory human review/submit step, and plugin/rule extensibility per site — which is strong validation that no incantation behind those principles is yet owned by anyone.

### Cited Findings

**Job-application agents**

| Repo | Stars / forks | License | Created / last push | Approach and notes |
|---|---|---|---|---|
| https://github.com/feder-cr/Jobs_Applier_AI_Agent (AIHawk, renamed from Auto_Jobs_Applier_AIHawk) | 32,899 / 4,789 | MIT | 2024-08-04 / 2026-12-10 | v1.0.0 relaunch (Nov 4, 2026) is a new program: resume -> search plan -> jobs from 38 public sources -> OrcaRouter LLM scoring -> fills fields in a visible browser -> nothing is sent until the user selects jobs and presses `a` + Enter; site plugins are Markdown files under `src/aihawk/plugins/`; 12 ATS covered per Tsenta (secondary); the older AIHawk app was archived/replaced and its docs site was offline — [repo](https://github.com/feder-cr/Jobs_Applier_AI_Agent); [Tsenta](https://tsenta.com/pricing); [feder-cr/invisible_dots](https://github.com/feder-cr/invisible_dots) (secondary) |
| https://github.com/GodsScion/Auto_job_applier_linkedIn | 3,089 / 851 | MIT | 2023-06-17 / 2026-11-08 | Selenium-based LinkedIn Easy Apply bot with external question banks and multi-user configs; 83 open issues; long-running community project |
| https://github.com/Pickle-Pixel/ApplyPilot | 1,923 / 671 | AGPL-3.0 | 2026-02-17 / 2026-03-08 | Autonomous pipeline (JobSpy sources -> LLM scoring -> Playwright apply); author's DEV post claims 1,000 applications in 2 days — [DEV post](https://dev.to/picklepixel/i-built-an-ai-agent-to-apply-to-1000-jobs-while-i-kept-building-things-3j64) (vendor claim); issue tracker reports Workday login walls and high failure rates in real use (secondary) |
| https://github.com/wodsuz/EasyApplyJobsBot | 842 / n/a | NOASSERTION | 2025 / 2026-05-18 | Undetected-chromedriver bot for LinkedIn, Glassdoor, etc.; unclear license; low maintenance signal |
| https://github.com/zapplyjobs/job-auto-apply | 285 / n/a | n/a | n/a | Wellfound and Instahyre auto-apply |
| https://github.com/slothsheepking/jobclaw | 241 / n/a | MIT | n/a | Boss直聘 and LinkedIn; Chinese-market focus |
| https://github.com/Rayyan9477/AutoApply-AI-Agentic-Browser-Automation-for-Job-Search | 85 / n/a | n/a | 2026 / 2026-12-15 | Agentic browser automation for job search; active Dec 2026 |
| https://github.com/AbhishekMandapmalvi/AutoApply | 23 / n/a | MIT | 2026 / 2026-04-13 | LinkedIn, Indeed, Greenhouse, Lever, Workday, Ashby |
| https://github.com/Ramidoz/applybot | n/a | n/a | 2026 | Playwright; LinkedIn Easy Apply, Greenhouse, Lever; stores LinkedIn session cookies to `sessions/linkedin_cookies.json`; demonstrates the session-hijack pattern platforms ban |
| https://github.com/manoj-ambatii/jobs-auto-apply | n/a | n/a | 2026-10-01 | LinkedIn/Naukri via Playwright MCP; created Oct 2026 |

**Generic form-filling extensions**

| Repo | Stars | License | Last push | Approach and notes |
|---|---|---|---|---|
| https://github.com/form-o-fill/form-o-fill-chrome-extension | 93 | MIT | 2020 | Programmable fill rules in JavaScript; rule-based, no AI; dormant |
| https://github.com/lovincyrus/job-autofiller | 58 | n/a | 2021 | Early open-source job-application autofiller; dormant |
| https://github.com/kalinplus/auto-filler | 42 | Apache-2.0 | 2026-09-22 | "秒填鸭": LLM semantic matching with any OpenAI-compatible API; data stored locally (IndexedDB + chrome.storage.local), no account; confidence per field with confirm-before-fill; PDF evidence library and client-side PDF merge; Chinese UI; Chrome and Firefox builds — [repo](https://github.com/kalinplus/auto-filler) |
| https://github.com/akkunchoi/Autofill-chrome-extension | 42 | n/a | 2024 | Generic autofill extension |
| https://github.com/jeffistyping/workpls | 41 | Apache-2.0 | 2022 | Job-application oriented; dormant |
| https://github.com/imfing/form-filler-chrome-extension | 17 | MIT | 2020 | Minimal form filler; dormant |
| https://github.com/Br1an67/OpenJobAutofill | 133 | MIT | 2026-05-13 | Privacy-first job-application autofill: profile and resumes stay in extension storage; local rules first; optional BYOK OpenAI-compatible API sends only page field labels and local profile field names (never values); marks fields green (filled) or orange (needs attention); user confirms and submits; load-unpacked install; Chinese UI — [repo](https://github.com/Br1an67/OpenJobAutofill) |

**Tiny commercial privacy-first entrants**
- Happlied (Chrome Web Store, updated Dec 11, 2026): 19 users; 5.0 from 8 ratings; positions itself as privacy-first with local resume parsing, no backend, and BYOK AI; declares no data collection — [Happlied CWS listing](https://chromewebstore.google.com/detail/happlied-job-application/hencoinghmbjlallojcnhkeblkcmjenm)

**Community sentiment**
- Hacker News: AIHawk Show HN drew 81 points and 64 comments (Oct 6, 2024) — [HN item](https://news.ycombinator.com/item?id=41756371); a 2025 post titled "Why I've decided to not build another job auto-apply bot" went unnoticed (2 points, 0 comments, Jun 17, 2025) — [HN item](https://news.ycombinator.com/item?id=44301013); Show HN launches for ApplyGhost (Mar 2026) and similar agents recur with low engagement — consistent with builder fatigue and user skepticism, not absence of demand.

---

## 8. Platform Rules, Anti-Bot, and Account Risk

### Takeaway
Major boards have written bans on unauthorized browser automation and AI agents that act on a member's behalf, while simultaneously building first-party agentic features and OAuth-gated agent access. The risk line falls between **assistive filling in the user's browser with the user clicking submit** and **automated submission at volume**; products that blur that line (LoopCV extension, cloud auto-apply) depend on platform tolerance that may end abruptly. Any product positioning should state its stance explicitly.

### Cited Findings

**LinkedIn**
- "Prohibited software and extensions" help article (updated late 2026) bans unauthorized third-party software including crawlers, bots, browser plug-ins/extensions, or AI agents that copy data, modify the page's appearance, or automate activity on LinkedIn; unauthorized tools may lead to degraded experience, restricted functionality or account restriction — [LinkedIn Help](https://www.linkedin.com/help/linkedin/answer/a1341387/prohibited-software-and-extensions?lang=en)
- The same article carves out authorized agentic tools via official APIs/OAuth, naming "LinkedIn Hiring Pro for Claude" and noting OAuth access is revocable; it warns against tools that ask for raw passwords or session tokens — [LinkedIn Help](https://www.linkedin.com/help/linkedin/answer/a1341387/prohibited-software-and-extensions?lang=en)
- Secondary reporting (BleepingComputer, Apr 2026; article URL not captured in these notes) says LinkedIn deploys scripts that detect roughly 6,000 known extensions (secondary; verify before publication)

**Indeed**
- Indeed's Terms of Service (last updated Sep 29, 2026) prohibit using bots, scripts, or AI agents to submit applications unless authorized; they also assert rights over application data, including reformatting and adding attribution, and disclose LLM processing of applicant materials — [Indeed Legal](https://www.indeed.com/legal)
- Indeed itself runs an "Apply For Me" auto-submit beta and a "Permitted AI Connector" beta; secondary reporting says it paused Apply For Me's automatic mode on Aug 4, 2026 — [Tsenta blog](https://tsenta.com/ai-agent) (competitor blog, secondary; verify on Indeed's own pages before citing)

**CAPTCHA and bot defenses**
- Automated cloud-apply tools advertise CAPTCHA solving (Resumly claims it solves reCAPTCHA) and email verification-code handling; this is exactly the layer platforms use to distinguish humans from bots, and it is a legal/ToS risk surface — [Resumly comparison](https://www.resumly.ai/compare/resumly-vs-kickresume) (competitor claim)
- Anti-bot capture and ToS are also an architecture clue: cloud agents require the user's credentials or email access in ways extension-based, human-in-the-loop tools do not. A review-before-submit extension using the user's live session sits on the safer side of the line.

---

## 9. Market Dynamics and Sentiment

### Takeaway
Application volume has exploded, employers are reacting with AI screening and stricter human interview steps, and the public narrative blames candidates and AI tools. The reputational opening is for products that explicitly *do not* mass-apply and that help a person apply well to fewer jobs; the commercial opening is for compliance and control (review, audit, no account bans, no credential sharing).

### Cited Findings

**Greenhouse 2026 Future of Hiring Employer Report (Nov 19, 2026)**
- Survey of 1,347 recruiters across the US, UK, Ireland, Germany and Australia; 90% of U.S. employers believe they have turned away real candidates whose applications seemed fake or AI-generated; 86% have changed their hiring process (57% added a human interview step); 81% have seen applicants try new ways to bypass screening (49% claiming skills they don't have, 28% hiding text in resumes); average time to fill a U.S. role is 62 days — [Greenhouse newsroom](https://www.greenhouse.com/newsroom/nine-in-ten-employers-believe-theyve-turned-away-real-candidates-as-ai-floods-job-applications) (vendor-sponsored survey)

**Reddit**
- A post titled "CEO of the top-rated hiring platform says job market is so bad candidates paying $20 to mass apply and driving bosses crazy" reached 2,319 points and 53 comments — [Reddit snapshot, Jul 31, 2026](https://reddit.sentinel-team.org/posts/1vabcr2/snapshots/2026-07-31T14%3A31%3A52.386985Z)
- Top comments: "AI Enshittification doom loop" (670 points), "Basically this is an ad for Greenhouse" (663 points), and a widely upvoted comment arguing automated rejections came first and AI tools merely brokered the inevitable; sentiment is cynical about both employers and auto-apply vendors — [Reddit snapshot](https://reddit.sentinel-team.org/posts/1vabcr2/snapshots/2026-07-31T14%3A31%3A52.386985Z)

**Volume arms race**
- ApplyPilot's creator claims 1,000 applications in 2 days (Feb 2026) — [DEV](https://dev.to/picklepixel/i-built-an-ai-agent-to-apply-to-1000-jobs-while-i-kept-building-things-3j64) (vendor claim)
- Tsenta sells 4,500 applications per 30-day cycle for $99, Resumly up to 1,800/month, Baela up to 750/month, and Simplify+ Autopilot grants 100/week — the top of the market is explicitly metered volume — [Tsenta pricing](https://tsenta.com/pricing); [Resumly](https://www.resumly.ai/compare/resumly-vs-kickresume); [Baela](https://baela.ai/compare/kickresume-vs-simplify/); [Simplify help](https://help.simplify.jobs/articles/5623502-whats-included-in-simplify-features-and-pricing)
- The "candidates paying $20 to mass apply" framing (Greenhouse CEO, via Reddit) matches the actual price points of LazyApply/JobCopilot-class tools, so the employer backlash is aimed at this price tier — [Reddit snapshot](https://reddit.sentinel-team.org/posts/1vabcr2/snapshots/2026-07-31T14%3A31%3A52.386985Z); [JobCopilot pricing](https://jobcopilot.com/pricing/)

**Pricing anchors**
- Autofill-only: $0 (Simplify free, Rezi free, Huntr free, JobWizard 30/week free).
- Autofill + AI writing: $13–$40/month (Teal+ $13/wk–$29/mo; JobWizard Plus $19.99/30d; Huntr Pro $26.66–$40/mo; Simplify+ $39.99/mo; LoopCV Standard ~$20/mo).
- Auto-apply: per credit/application tiers from ~$19/mo (Tsenta 600 apps; LoopCV ~$20–$90/mo; Baela $24.99–$44.99/mo; Simplify+ $19.99/wk–$89.99/quarter with 100 credits/wk; JobCopilot ~$28–$32/mo equivalent).
- Done-for-you: LoopCV Done For You ~$89.99/mo; Baela/others up to ~$45+/mo; Kickresume human proofreading $30/resume.

**Criticism patterns**
- LazyApply: 2.1/5 Trustpilot, support and refund complaints, 58% one-star — [Trustpilot](https://www.trustpilot.com/review/lazyapply.com)
- JobCopilot: no free plan, signup-gated real prices, refunds limited to technical faults in first 7 days — [JobCopilot pricing](https://jobcopilot.com/pricing/); [JobApplicationToolReviews](https://jobapplicationtoolreviews.com/reviews/jobcopilot/)
- Jobright: pricing page missing; conflicting third-party prices — [Sprad](https://sprad.io/blog/jobright-review); [Kickresume](https://www.kickresume.com/en/blog/best-ai-resume-tailoring-tools/)
- LoopCV extension: "beta testing mode", 3.4/5 from 22 ratings despite 30K users — [FastApply](https://blog.fastapply.co/fastapply-vs-loopcv-review-and-comparison-2026) (secondary)
- Review sites are often competitors (Resumly, Baela, JobsAICopilot, Tsenta, Kickresume, FastApply all sell adjacent products); treat their comparative claims as directional and prefer vendor pages for factual pricing.

---

## 10. Privacy and Trust Signals

### Takeaway
Almost nobody in commercial job autofill markets data locality; most market AI capability and speed. Privacy-first appears only in tiny projects and in generic reassurances ("encrypted"). Meanwhile Chrome itself is moving data processing to the cloud by default for "smarter form understanding," and agentic browsers read every page. A credible local-first/exportable profile with transparent AI data flow is defensible differentiation, not table stakes.

### Cited Findings

**Commercial norm: account + cloud profile**
- Simplify, JobWizard, Jobright, Huntr, Rezi, Careerflow, EarnBetter, LoopCV, JobCopilot and Tsenta all require creating an account and syncing a profile or resume before autofill; no public documentation reviewed describes a local-only mode — [Simplify](https://simplify.jobs/); [JobWizard pricing](https://jobwizard.ai/pricing); [Careerflow autofill](https://www.careerflow.ai/autofill); [LoopCV pricing](https://loopcv.pro/pricing/); [JobCopilot pricing](https://jobcopilot.com/pricing/); [Tsenta pricing](https://tsenta.com/pricing)
- Careerflow states profile data is stored encrypted; no independent audit or local-only opt-out was found — [Careerflow autofill](https://www.careerflow.ai/autofill)
- Chrome Web Store listings disclose data categories: Kickresume's cover-letter extension declares handling of personally identifiable information and website content — [Kickresume CWS](https://chromewebstore.google.com/detail/ai-cover-letter-generator/khgnimeiihiohfhdjbailflcfgjjlgamo)
- Chrome built-in: "smarter form understanding" processes content URLs in Google's cloud and is on by default when signed in; enhanced autofill reads Gmail; re-auth mitigates sensitive-field exposure — [Chrome Help](https://support.google.com/chrome/answer/142893)
- Agentic browsers read pages under the user's logins and send content to a cloud model; Anthropic mitigates prompt injection with probes and classifiers and asks before sensitive actions, but calls the feature "still risky" — [Claude Help Center](https://support.claude.com/en/articles/12012173-get-started-with-claude-in-chrome); [Anthropic GA post](https://claude.com/resources/articles/claude-in-chrome-generally-available)

**Privacy-first entrants (small but real)**
- OpenJobAutofill: resume data stays in local extension storage; AI is optional BYOK; AI requests contain only page field labels and profile field names, never values; user submits — [OpenJobAutofill](https://github.com/Br1an67/OpenJobAutofill)
- kalinplus/auto-filler: all data in IndexedDB and chrome.storage.local, no account; local PDF merging; BYOK — [kalinplus/auto-filler](https://github.com/kalinplus/auto-filler)
- Happlied: local PDF parsing, no backend, BYOK AI, declares no data collection; 19 users — [Happlied CWS](https://chromewebstore.google.com/detail/happlied-job-application/hencoinghmbjlallojcnhkeblkcmjenm)
- Chrome's own re-authentication and per-category save/fill toggles show that users already expect granular control over sensitive fields (identity docs, payment) — [Chrome Help](https://support.google.com/chrome/answer/142893)

---

## 11. Table Stakes and White Space

### Table Stakes (observed across leaders; absence is a visible gap to users)

1. **Resume/PDF import into a structured profile** that fills name, contact, work history, education, skills and dates without retyping — [JobWizard CWS](https://chromewebstore.google.com/detail/jobwizard-ai-job-applicat/kbhgdbfkbgkokgkkdhnnlmkhnokjmfib); [Simplify help](https://help.simplify.jobs/articles/5623502-whats-included-in-simplify-features-and-pricing)
2. **Multiple resume variants / documents** (Simplify+ keeps multiple uploaded resumes; free replaces; cover-letter templates) — [Simplify help](https://help.simplify.jobs/articles/5623502-whats-included-in-simplify-features-and-pricing)
3. **Broad ATS coverage with custom-question handling**: text, dropdowns, checkboxes, radios, multi-page forms, dates; named coverage of Workday, Greenhouse, Lever, Ashby, iCIMS, Taleo, SmartRecruiters — [JobWizard pricing](https://jobwizard.ai/pricing); [JobWizard CWS](https://chromewebstore.google.com/detail/jobwizard-ai-job-applicat/kbhgdbfkbgkokgkkdhnnlmkhnokjmfib); [Simplify comparison](https://baela.ai/compare/kickresume-vs-simplify/)
4. **Saved answers / question bank**: reuse prior screening answers, compensation expectations, work authorization, sponsorship, EEO/preferences; LoopCV and LoopCV Premium explicitly collect and reuse previously answered questions; JobWizard sells "Answer it" credits — [LoopCV knowledge base](https://loopcv.freshdesk.com/support/solutions/articles/103000399849-knowledge-base); [JobWizard pricing](https://jobwizard.ai/pricing)
5. **Review-before-submit as the default** with clear per-field visibility (Simplify Copilot, JobWizard "review every field, then submit", Careerflow) — [Simplify help](https://help.simplify.jobs/articles/5623502-whats-included-in-simplify-features-and-pricing); [JobWizard CWS](https://chromewebstore.google.com/detail/jobwizard-ai-job-applicat/kbhgdbfkbgkokgkkdhnnlmkhnokjmfib)
6. **Application tracker** with job capture, status and email/reply sync (Simplify tracker + Gmail, JobWizard kanban + Gmail forwarding, Huntr 100 jobs free, Teal infinite tracking, Tsenta reply monitoring) — [JobWizard pricing](https://jobwizard.ai/pricing); [Huntr pricing](https://huntr.co/pricing); [Teal pricing](https://www.tealhq.com/pricing); [Tsenta pricing](https://tsenta.com/pricing)
7. **AI resume tailoring + cover letters + open-ended answers** as the paid upsell — [Simplify help](https://help.simplify.jobs/articles/5623502-whats-included-in-simplify-features-and-pricing); [Kickresume blog](https://www.kickresume.com/en/blog/best-ai-resume-tailoring-tools/)
8. **Free-tier autofill with usage caps or unlimited** as the acquisition channel; paid tiers for volume or AI — [Simplify](https://help.simplify.jobs/articles/5623502-whats-included-in-simplify-features-and-pricing); [Rezi](https://www.rezi.ai/rezi-chrome-extension); [Huntr](https://huntr.co/pricing)
9. **Distribution beyond the extension**: web dashboard, mobile/iOS (Simplify Safari), email ingestion, and now MCP/agent connectors (Simplify in Claude/ChatGPT/Codex/Grok/Gemini; Tsenta MCP server; LinkedIn's official Claude connector) — [Simplify help](https://help.simplify.jobs/articles/5623502-whats-included-in-simplify-features-and-pricing); [Tsenta pricing](https://tsenta.com/pricing)
10. **Explicit submission stance** in messaging — either "never submits" (JobWizard) or "auto-submits on supported jobs" (Simplify Autopilot, LoopCV, JobCopilot) — because that is the axis users and platforms care about — [JobWizard CWS](https://chromewebstore.google.com/detail/jobwizard-ai-job-applicat/kbhgdbfkbgkokgkkdhnnlmkhnokjmfib); [Simplify help](https://help.simplify.jobs/articles/5623502-whats-included-in-simplify-features-and-pricing)

### White Space (thinly served or unclaimed in Dec 2026)

1. **Scaled privacy-first, local-first job autofill.** No commercial leader offers a local-only profile, on-device matching, BYOK AI with field-label-only transmission, or an exportable context file; the only examples are tiny (Happlied 19 users; OpenJobAutofill 133 stars; kalinplus 42 stars). Chrome's own defaults are cloud-processing, and agentic browsers are cloud-LLM, so data locality is a genuine wedge for privacy-conscious applicants (immigration, health, salary, EEO data).
2. **General, domain-extensible form filling between "dumb autofill" and "browser agent."** Job tools are hard-coded to ATS sites; Chrome native is shallow; Magical left the category; Text Blaze is snippets; Comet/Claude/Gemini are opaque, paid, cloud agents. An extensible engine for structured personal data + answer bank that handles job applications first and then admissions, benefits, government and healthcare intake forms has no clear owner. The sibling notes in this folder cover data-model and compliance implications of that expansion.
3. **Audit trail, provenance, and confidence per field.** OpenJobAutofill marks filled vs needs-attention fields; kalinplus shows confidence and asks for confirmation before filling; LoopCV queues questions for later. No commercial leader markets a reviewable per-application record of what was submitted, which resume version was used, which answers were auto-filled vs edited, or a diff before submission. In a 90%-of-employers-suspect-AI environment, verifiable accuracy and human authorship is a trust feature.
4. **Learning answer bank that improves from corrections.** Simplest version: correct a screening answer once, reuse forever across forms, with scoped visibility (never share salary/EEO unless asked). LoopCV Approx does a static version (previously answered questions, Premium only); no one makes it a first-class, portable, user-owned knowledge base.
5. **Human-in-the-loop by design, as a brand.** Every leader either hides auto-apply behind paid tiers or builds it as the headline. A product that never auto-submits, uses the user's own browser session on official application pages, and says so publicly is positioned on the right side of LinkedIn/Indeed rules and the Greenhouse/Reddit backlash — while still competing with Simplify's free Copilot on speed.
6. **Compliance-safe posture as a feature.** No third-party extension publishes a "works with platform rules / no credential sharing / no mass-apply" statement; LinkedIn and Indeed have explicit OAuth-authorized agent paths and explicit bans on unofficial automation, and none of the job-autofill players builds for the sanctioned path. Tracking authorized APIs/OAuth as they appear (LinkedIn Hiring Pro in Claude; Indeed Permitted AI Connector beta) is an option value.
7. **Non-US boards and languages.** US leaders center Workday/Greenhouse; LoopCV covers EU boards (StepStone, Reed, GulfTalent); open-source work covers Naukri, Boss直聘, Instahyre, Wellfound. Localized field vocabularies and non-English resumes (including non-Latin scripts) are underserved by commercial English-first products.
8. **Agent/MCP interoperability for a form-filling layer.** Simplify and Tsenta already ship MCP/agent connectors, and Claude/Gemini fill forms generically. An extension with a local, auditable form-filling engine could serve as the "hands and memory" for agents while enforcing review and never exposing raw profile values to the cloud model — a complementary position rather than competing with the agent platforms.

### Threats and Counter-Signals

- **Commoditization from the browser**: Chrome's "smarter form understanding" is on by default, and Gemini enhanced autofill reads Gmail; Claude in Chrome and Gemini auto browse fill generic forms. Basic name/address/education filling is trending to $0 and built-in.
- **Platform enforcement**: extensions that automate LinkedIn/Indeed without OAuth risk account restrictions, and enforcement is reported to be systematic (secondary: ~6,000 extensions scanned). Auto-submit is the highest-risk product surface.
- **Consolidation and exits**: Teal absorbed Ramped; Magical left general form filling for healthcare workflows; MultiOn disappeared; OpenAI retired two consumer agent products in 2026. Consumer form-filling standalone businesses are hard; durable value sits in trust, data control, and workflow depth.
- **Competitor-owned "research"**: much of the easiest-to-find comparative data (Resumly, Baela, JobsAICopilot, Tsenta, Kickresume, Cover Me, FastApply) comes from vendors selling the same category; treat their user counts and feature tables as directional.

---

## 12. Source Index (Dec 2026 reads)

**Vendor / official**
- Simplify help (pricing, Autopilot, MCP): https://help.simplify.jobs/articles/5623502-whats-included-in-simplify-features-and-pricing
- JobWizard: https://jobwizard.ai/ and https://jobwizard.ai/pricing; CWS: https://chromewebstore.google.com/detail/jobwizard-ai-job-applicat/kbhgdbfkbgkokgkkdhnnlmkhnokjmfib
- Teal pricing: https://www.tealhq.com/pricing; Teal-Ramped: https://www.businesswire.com/news/home/20251211855070/en/Ramped-Careers-Announces-Sale-to-Teal-Expanding-Its-AI-Powered-Job-Search-Platform-Into-Automated-Applications
- Careerflow: https://www.careerflow.ai/autofill
- Huntr: https://huntr.co/pricing
- Rezi: https://www.rezi.ai/rezi-chrome-extension; https://chromewebstore.google.com/detail/rezi-ai-autofill-job-appl/jkcdmgcaamddgioenedkdhbegbaokcek
- EarnBetter CWS: https://chromewebstore.google.com/detail/earnbetter-ai-autofill-fo/dipmddknpfmlbdladkhofaimddikfdmc
- JobCopilot: https://jobcopilot.com/pricing/
- LoopCV: https://loopcv.pro/pricing/; https://loopcv.freshdesk.com/support/solutions/articles/103000399849-knowledge-base
- LazyApply Trustpilot: https://www.trustpilot.com/review/lazyapply.com
- Tsenta: https://tsenta.com/pricing; https://help.tsenta.com/; https://tsenta.com/ai-agent
- Resumly: https://www.resumly.ai/compare/resumly-vs-kickresume
- Baela: https://baela.ai/compare/kickresume-vs-simplify/
- Kickresume: https://www.kickresume.com/en/pricing/; https://www.kickresume.com/en/blog/best-ai-resume-tailoring-tools/; CWS: https://chromewebstore.google.com/detail/ai-cover-letter-generator/khgnimeiihiohfhdjbailflcfgjjlgamo
- Chrome Help autofill: https://support.google.com/chrome/answer/142893; auto browse: https://support.google.com/chrome/answer/16821166
- Magical: https://www.getmagical.com/; https://adamgtm.com/brand/magical/
- Text Blaze: https://blaze.today/
- Claude in Chrome: https://claude.com/claude-in-chrome; https://claude.com/resources/articles/claude-in-chrome-generally-available; https://support.claude.com/en/articles/12012173-get-started-with-claude-in-chrome
- OpenAI agentic tools: https://help.openai.com/en/articles/20001275-agentic-tools-in-chatgpt
- LinkedIn prohibited software: https://www.linkedin.com/help/linkedin/answer/a1341387/prohibited-software-and-extensions?lang=en
- LinkedIn Hiring Pro: https://news.linkedin.com/2026/making-it-easier-for-small-businesses-to-hire-on-linkedin; https://claude.com/marketplace/plugins/linkedin-hiring-pro; https://www.linkedin.com/help/linkedin/answer/a6895976
- Indeed legal: https://www.indeed.com/legal
- Greenhouse report: https://www.greenhouse.com/newsroom/nine-in-ten-employers-believe-theyve-turned-away-real-candidates-as-ai-floods-job-applications
- Happlied CWS: https://chromewebstore.google.com/detail/happlied-job-application/hencoinghmbjlallojcnhkeblkcmjenm

**Open source**
- AIHawk: https://github.com/feder-cr/Jobs_Applier_AI_Agent; https://github.com/feder-cr/invisible_dots
- Auto_job_applier_linkedIn: https://github.com/GodsScion/Auto_job_applier_linkedIn
- ApplyPilot: https://github.com/Pickle-Pixel/ApplyPilot; https://dev.to/picklepixel/i-built-an-ai-agent-to-apply-to-1000-jobs-while-i-kept-building-things-3j64
- EasyApplyJobsBot: https://github.com/wodsuz/EasyApplyJobsBot
- job-auto-apply: https://github.com/zapplyjobs/job-auto-apply
- jobclaw: https://github.com/slothsheepking/jobclaw
- Rayyan9477 agent: https://github.com/Rayyan9477/AutoApply-AI-Agentic-Browser-Automation-for-Job-Search
- AutoApply (AbhishekMandapmalvi): https://github.com/AbhishekMandapmalvi/AutoApply
- applybot: https://github.com/Ramidoz/applybot
- jobs-auto-apply: https://github.com/manoj-ambatii/jobs-auto-apply
- form-o-fill: https://github.com/form-o-fill/form-o-fill-chrome-extension
- kalinplus/auto-filler: https://github.com/kalinplus/auto-filler
- workpls: https://github.com/jeffistyping/workpls
- job-autofiller: https://github.com/lovincyrus/job-autofiller
- imfing form filler: https://github.com/imfing/form-filler-chrome-extension
- akkunchoi autofill: https://github.com/akkunchoi/Autofill-chrome-extension
- OpenJobAutofill: https://github.com/Br1an67/OpenJobAutofill

**Secondary / competitive**
- JobsAICopilot 25-tool table: https://jobsaicopilot.com/ai-job-application-tools-compared/ (updated Dec 1, 2026); JobCopilot review: https://jobapplicationtoolreviews.com/reviews/jobcopilot/; Kickresume review: https://jobsaicopilot.com/kickresume-review/
- Cover Me guide: https://www.cover-me.dev/guides/best-chrome-extensions-for-job-applications (Dec 16, 2026)
- Sprad Jobright review: https://sprad.io/blog/jobright-review; Jobity Jobright review: https://www.jobity.io/blog/jobright-review
- FastApply vs LoopCV: https://blog.fastapply.co/fastapply-vs-loopcv-review-and-comparison-2026 (Oct 2026, competitor)
- PulseSignal LoopCV pricing: https://getpulsesignal.com/pricing/loopcv (Dec 20, 2026)
- Vinayak Kapoor tracker comparison: https://vinayakapoor.com/free-job-application-tracker/ (Oct 2026)
- Pandromeda browser comparison: https://pandromeda.com/software/chatgpt-atlas-vs-perplexity-comet-vs-edge-copilot-mode-compared
- MultiOn status: https://status.multion.ai/; Hokai MultiOn alternatives: https://hokai.io/guides/multion-alternatives-2026
- Reddit thread snapshot: https://reddit.sentinel-team.org/posts/1vabcr2/snapshots/2026-07-31T14%3A31%3A52.386985Z
- HN: https://news.ycombinator.com/item?id=41756371; https://news.ycombinator.com/item?id=44301013
