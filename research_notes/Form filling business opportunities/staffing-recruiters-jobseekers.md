# Form-filling assistant for staffing/recruitment agencies (US and India) + job-seeker volume update

Scope: a browser extension that fills web forms (VMS, client ATS portals, vendor portals, onboarding forms) from a reviewed candidate profile/resume, with a human clicking submit. Research date: 21 Dec 2026. Number of tool calls: about 18. Most hard numbers on time per submission come from **vendor marketing** (Bullhorn, Saply, Staffing Engine). I found no independent study, so treat them as directional.

## 1. Submission workflow, time per submission, volume, and evidence of re-typing pain

### Takeaway
Re-keying candidate data into client VMS/portals is a pain the industry openly acknowledges. Vendors estimate a manual submittal at about 20–45 min, and ATS-to-VMS integrations cut it to about 4–10 min. A recruiter submits about 8–15 candidates a week at mid-volume. Most VMSs have no open supplier-side submission API, so a person still has to type into the portal. That is the gap a human-in-the-loop browser filler would fill.

### Cited Findings
- **Workflow.** The recruiter leaves the ATS, finds the right VMS login, navigates the VMS, then copies and pastes candidate information. Bullhorn describes this as a complex, multi-step process. — [Bullhorn VMS blog search results](https://www.bullhorn.com/au/?p=18715); [Bullhorn VMS Sync overview](https://kb.bullhorn.com/vmssync/Content/VMSSync/Topics/vmsSyncOverview.htm)
- **Fields re-keyed on each submission.** Name, contact details, availability, bill rate, and answers to the client's screening questions. The recruiter may also have to reformat the CV to the client's template and anonymize it for blind-screening programs. A supplier guide says this work is the same whether the portal is Beeline or Fieldglass, and calls it "where a multi-VMS desk quietly loses hours." — [Saply: VMS Integration (2026)](https://www.saply.ai/blog/vms-integration/); [Saply: Submit CV to SAP Fieldglass](https://www.saply.ai/blog/submit-cv-to-sap-fieldglass/)
- **No supplier API.** "Many VMS platforms still lack an open supplier API." Some manual submission is unavoidable. — [Saply: VMS Integration](https://www.saply.ai/blog/vms-integration/); [Saply: VMS Staffing economics](https://www.saply.ai/blog/vendor-management-system-staffing/)
- **Time per submission (manual), vendor estimates:**
  - 30–45 min per submittal, depending on seniority and vertical — [Staffing Engine](https://staffingengine.ai/10x-team-productivity-protect-your-data-and-reduce-manual-tasks-by-up-to-90-with-staffing-enginegpt/)
  - 20–40 min of reformatting and re-keying per client VMS — [Saply: VMS staffing economics](https://www.saply.ai/blog/vendor-management-system-staffing/)
  - 30–60 min of CV formatting and tailoring per candidate, called "the largest time drain" — [Saply: recruiter KPIs, 15 May 2026](https://www.saply.ai/blog/how-to-measure-recruiter-performance/)
- **Time per submission (automated):**
  - ManpowerGroup went from a "20-minute SLA" to a "4-minute SLA" after Bullhorn VMS Sync. One person now handles work that "an entire team" used to do, and the process previously used "five different tools." — [Bullhorn: ManpowerGroup case study](https://www.bullhorn.com/customers/manpowergroup-vms-sync/)
  - Bullhorn's earlier launch claimed it saves "5–20 minutes of data entry time per req." — [onlinemarketplaces.com on Bullhorn](https://www.onlinemarketplaces.com/articles/bullhorn-bolsters-its-automated-recruiting-features/)
  - Trusted Health (a healthcare staffing marketplace) cut its median from 22–38 min in 2023 to about 8 min. — [Trusted Health](https://www.trustedhealth.com/company/submission-speed-story)
- **Volume.**
  - 8–15 qualified, formatted CVs per recruiter per week for mid-volume roles, and 3–6 for senior or specialist searches.
  - Strong submit-to-interview conversion is 50–70%.
  - Top teams submit within 24–48 hours, and high-volume roles in under 4 hours.
  - These are Saply's own benchmarks with no external citation. — [Saply KPIs](https://www.saply.ai/blog/how-to-measure-recruiter-performance/)
- **Survey (unverified).** A Bullhorn post reportedly says close to 60% of agencies screen and submit candidates completely manually, and 46% are unhappy with the time spent submitting through VMS portals. I could not find the original page with the wording, year, or sample size. The fetched Bullhorn page did not contain these stats. — [Bullhorn search snippet](https://www.bullhorn.com/uk/?p=80146)
- **Bench sales / C2C (India-based, US shift).** Job postings describe "marketing bench consultants for C2C contract roles, applying to vendor requirements, and driving daily submissions and follow-ups." CRMs for this segment track weekly submission goals per recruiter. — [Dice: bench sales recruiter](https://www.dice.com/job-detail/1f1f29ae-ed2f-48d5-8d36-f8f7971ff30a); [Careerflow for bench sales](https://careerflow.ai/organizations/bench-sales-recruiters); [Ceipal KB: bulk bench submissions to vendor](https://knowledgebase.ceipal.com/?p=796)
- **Prime vendors' own portals.** Many US primes run their own vendor portals, for example Zoho Recruit's Vendor Portal, which "lets vendors login and submit their candidates to your job openings." So a bench recruiter faces many different portal forms, not just the big VMSs. — [Zoho Recruit Vendor Portal](https://help.zoho.com/portal/en/kb/recruit/self-service-portal/vendor-portal/articles/vendor-portal)

### Inferences
- A realistic saving for a browser autofill tool where the human reviews and submits is about 10–15 min per submission. That is the gap between the manual 20–30 min and roughly 8–10 min of review, attachment upload, and screening-question edits. It will not match a full API integration's 4 min.
- The strongest fit is long-tail portals that Bullhorn VMS Sync does not cover (it claims 40–60+ VMSs): client career sites (Workday, iCIMS, Taleo), prime-vendor portals, government portals, and agencies not on Bullhorn. Small agencies and Indian C2C vendors usually don't have, or can't afford, enterprise VMS integration.
- Bench sales volume is likely much higher than 8–15 a week, because C2C marketing is a volume game. No public source confirms this (see Gaps).

### Gaps
- No Reddit or LinkedIn practitioner threads came up in the searches. Searches returned only vendor content, so I have no verbatim practitioner pain quotes. This needs manual Reddit/LinkedIn mining or interviews.
- No public daily submission quota for bench sales recruiters. Internal KPIs are not published.
- No independent time-and-motion study of VMS submission.
- I did not check G2 reviews of Bullhorn, Ceipal, or JobDiva for complaints about VMS submission.

## 2. Practitioner counts (US and India)

### Takeaway
- **US:** about 22–26k staffing and recruiting firms, a $183B market in 2026. Agency-employee and recruiter headcounts are only loosely sourced: about 345k agency employees, and about 264k people with the exact title "recruiter" (2021, which includes corporate recruiters).
- **India:** the organized staffing body (ISF) is large in workforce terms, but there is no count of IT staffing or bench-sales vendors serving US clients.

### Cited Findings
- **US firm count:**
  - Nearly 26,000 US staffing and recruiting agencies, about 57% in temp/contract. This is a secondary source citing ASA, from April 2025. — [Altline roundup citing ASA](https://altline.sobanco.com/staffing-recruitment-statistics/); ASA stats page: [ASA Staffing Industry Statistics](https://americanstaffing.net/staffing-industry-statistics/)
  - IBISWorld counts 22,370 Employment & Recruiting Agencies businesses in the US (2026). — [IBISWorld](https://www.ibisworld.com/industry-statistics/number-of-businesses/employment-recruiting-agencies-united-states/)
  - Crestmont says "25,000+," with no primary source. — [Crestmont Capital](https://www.crestmontcapital.com/blog/staffing-industry-statistics-2026)
- **Concentration.** SIA's 2026 list has 214 firms with ≥$100M in US staffing revenue in 2025. Together they earn $122.4B, 69% of the market. So the remaining ~25k firms are mostly small. — [SIA via search](https://www.staffingindustry.com/editorial/healthcare-staffing-report/allegis-aya-and-insight-global-top-sia-list-of-largest-staffing-firms)
- **Market size.** SIA projects US staffing revenue of $183.1B in 2026 (+2.4%). — [SIA Sept 2026 forecast](https://www.staffingindustry.com/research/research-reports/americas/us-staffing-industry-forecast-september-2026-update)
- **Temp workforce.** About 2.0M temp and contract employees per average week in 2025, and 9.5M people placed in 2025, down from about 11M in 2024. Q2 2026 staffing employment was +0.6% YoY. — [ASA](https://americanstaffing.net/staffing-industry-statistics/); [ASA Q2 2026](https://americanstaffing.net/posts/2026/09/22/staffing-industry-grows/)
- **BLS HR specialists, which include recruiters:**
  - 944,300 jobs in 2024, with a median wage of $72,910 (May 2024).
  - The 2025-base projection is 939,700 jobs and 6% growth to 2035.
  - — [BLS OOH](https://www.bls.gov/ooh/business-and-financial/human-resources-specialists.htm)
- **Recruiters by exact title.** 264,153 in 2021, up from 201,595 in 2017. This includes corporate recruiters and is old data. — [FMC Group](https://fmcgroup.com/how-many-recruiters-are-there-in-the-us/)
- **Agency employees.** IBISWorld reports 345,356 employees at Employment & Recruiting Agencies in 2025. This is all roles, not just recruiters. — [IBISWorld](https://www.ibisworld.com/industry-statistics/employment/employment-recruiting-agencies-united-states/)
- **Bullhorn reach.** "More than 10,000 companies rely on Bullhorn." Bullhorn has 300+ marketplace partners. — [Bullhorn blog footer](https://www.bullhorn.com/customer-blog/submit-quality-candidates-faster-by-automating-your-vms-business/)
- **India (ISF):**
  - 121 member companies and 1.66M contract workforce (2024 report). Members had 1.91M flexi-workers in a later report.
  - The IT staffing segment was $4.9B in FY24 with a 597,000 workforce, forecast at 7% CAGR from FY24 to FY26.
  - — [ISF 2024 annual report PDF](https://white-force.com/plus/src/investor_Doc/1741692998_Indian%20Staffing%20Federation%20-%20Staffing%20Employment%20Trends%20Annual%20Report%202024.pdf); [Business Standard on ISF IT staffing](https://business-standard.com/industry/news/it-flexi-staffing-space-to-grow-steadily-at-7-till-fy26-isf-report-124111401656_1.html)
  - Note: ISF covers organized domestic flexi-staffing, not the US-facing C2C/bench-sales vendor ecosystem.

### Inferences
- **US addressable seats (assumption).** If firms average about 6–10 recruiters (consistent with roughly 345k agency employees across about 25k firms, with large firms skewing the mean), US agency recruiters number about 150k–250k. Perhaps 40–60% of them submit regularly into VMS or client portals (contract/IT/healthcare/light-industrial desks). That gives about 60k–150k target seats. Both the recruiters-per-firm and VMS-share figures are assumptions, not sourced.
- **India bench sales.** The US-facing IT staffing / C2C vendor ecosystem (Hyderabad, Bengaluru, Chennai, NCR, plus US-incorporated small primes) plausibly has tens of thousands of bench-sales and US-IT recruiters. I found no citable count.

### Gaps
- No ASA or SIA primary figure for the number of internal recruiters at US staffing firms.
- No share of US contingent spend or submissions flowing through VMS/MSP. SIA publishes this, but it is paywalled.
- No NASSCOM or ISF count of Indian firms doing US IT staffing or bench sales. A possible proxy is H-1B/LCA employer counts from DOL data (not checked).

## 3. Current tooling, spend per seat, and existing submission automation

### Takeaway
- **ATS seats:** from $25/user/month (Ceipal) to $99–165+ (Bullhorn). JobDiva is quote-only.
- **VMS submission automation:** Bullhorn VMS Sync dominates. It is quote-only, Bullhorn-only, and limited to supported VMSs. Saply is a newer entrant on the CV/VMS side.
- **Gaps for a cheap tool:** no recruiter-focused, ATS-agnostic browser filler covering arbitrary portals turned up.

### Cited Findings
- **Bullhorn.** Starter is $99/user/month and Core is $165/user/month. Pro and Max are quote-only. Third-party estimates put the range at about $99–315/user/month. — [Bullhorn small-agency pricing](https://www.bullhorn.com/small-agency-software/pricing/); [Pin: Bullhorn pricing](https://pin.com/blog/bullhorn-pricing); [100Hires](https://100hires.com/bullhorn-pricing.html)
- **Ceipal.** From $25/user/month, billed monthly. Ceipal is popular with US IT/C2C staffing firms and Indian vendors. — [Capterra: Ceipal pricing](https://www.capterra.com/p/226634/CEIPAL-ATS/pricing/)
- **JobDiva.** Customer-specific quote, with no public price. — [100Hires: Bullhorn vs JobDiva](https://100hires.com/bullhorn-vs-jobdiva.html)
- **Bullhorn VMS Sync:**
  - It "parses, cleans, and normalizes data" from VMSs into the ATS, and a submittal add-on submits candidates from the ATS to the VMS with attachments.
  - It covers "Fieldglass, Beeline, IQ Navigator, and 40 others," with another page citing 60+.
  - A 2020-era release named 135 staffing companies using it, including AMN Healthcare and Randstad Healthcare.
  - Pricing goes through an account manager.
  - The Feb 2025 update added submittal mapping, auto-populate from the last submission, and draft submissions.
  - — [Bullhorn VMS automation](https://bullhorn.com/products/vms-automation/); [VMS Sync KB](https://kb.bullhorn.com/vmssync/Content/VMSSync/VMSSyncHome.htm); [Bullhorn blog Feb 2025](https://www.bullhorn.com/customer-blog/submit-quality-candidates-faster-by-automating-your-vms-business/)
- **Case study.** Jacobsen Group reported a "5x increase in fill rate" after VMS Sync, per a vendor case study. — [Bullhorn search results](https://www.bullhorn.com/?p=92107)
- **Saply.** Markets CV formatting and VMS-supplier workflow ("CV Intelligence") and publishes Fieldglass/Beeline supplier guides. It has a free tier, and its prices were not visible. — [Saply](https://www.saply.ai/blog/vms-integration/)
- **Staffing Engine.** Markets an AI submittal writer claiming "up to 90%" reduction in manual tasks. — [Staffing Engine](https://staffingengine.ai/10x-team-productivity-protect-your-data-and-reduce-manual-tasks-by-up-to-90-with-staffing-enginegpt/)
- **Other tools.**
  - Healthcare VMS automation vendors exist: VARS Health ([link](https://www.varshealth.com/post/vms-automation-healthcare-staffing)) and NinjaHire for MSP workflows ([link](https://ninjahire.co/thoughts/recruiting-workflow-automation-msp-staffing)).
  - Careerflow offers a bench-sales CRM (demo only, no price). Its autofill feature is for job seekers, not for vendor-portal submission. — [Careerflow](https://careerflow.ai/organizations/bench-sales-recruiters)

### Inferences
- **Price anchor.** Agencies already pay $25–165+/seat for an ATS. A submission filler at $20–50/seat/month (US) or $8–15 (India) is a small add-on. It is easiest to justify with "saves 2+ hrs/week per recruiter."
- **Positioning.** Bullhorn VMS Sync is the incumbent for big VMSs inside Bullhorn shops. The wedge is ATS-agnostic coverage (Ceipal, JobDiva, Zoho Recruit, spreadsheets) plus long-tail portals. A distribution path is a Bullhorn Marketplace or Ceipal integration.

### Gaps
- No pricing for VMS Sync, Saply, or Staffing Engine.
- Did not verify Daxtra, Sense, or Herefish (now Bullhorn Automation) for portal-submission features. They are mainly parsing, engagement, and workflow tools.
- No list of existing recruiter-focused Chrome autofill extensions was compiled.

## 4. Do VMS/ATS terms prohibit automation? (platform risk)

### Takeaway
No explicit Fieldglass supplier rule against browser automation turned up. SAP's general website terms ban automated scraping, and Fieldglass suppliers sign an agreement with SAP whose user license was not reviewed. A human-reviewed, human-submitted autofill tool is lower risk than an autonomous bot, but this is unverified.

### Cited Findings
- **SAP website terms.** These prohibit "any automated data gathering or extraction methods designed to scrape or extract data from SAP Websites." Whether they govern Fieldglass depends on the governing agreement. — [SAP Terms of Use](https://www.sap.com/about/legal/terms-of-use.html)
- **Fieldglass supplier access.** Suppliers must "(i) register through the Cloud Service; (ii) enter an agreement with SAP." The supplement found contains no bot language. — [SAP Ariba/Fieldglass Cloud Services Supplement v11 2025](https://assets.cdn.sap.com/agreements/product-use-and-support-terms/cls/en/sap-ariba-sap-business-network-and-fieldglass-cloud-services-supplement-english-v11-2025.pdf)
- **Where a restriction would likely sit.** The Fieldglass user license agreement is referenced in SAP KB 3785043 (not reviewed). — [SAP KB](https://userapps.support.sap.com/sap/support/knowledge/en/3785043)
- **Client rules still apply.** Client VMS rules apply even through a connector: "pushing data through a connector does not exempt you from them." — [Saply](https://www.saply.ai/blog/vms-integration/)

### Inferences
- **Main risks:**
  - Breaking DOM selectors in portals that update frequently.
  - Client MSP program rules on duplicate submissions and right-to-represent.
  - Bot detection, if submissions are fully automated.
- Keeping a human click on "submit" and avoiding scraping of VMS data is the safer posture.
- **Data protection.** Candidate PII (and SSN-last-4 or DOB fields often requested) means SOC 2 and data-handling questions will come up with mid-size agencies.

### Gaps
- Not checked: the Beeline, VNDLY (Workday), Coupa VMS, Workday, iCIMS, or Taleo terms on automation.

## 5. Bottom-up market estimate (recruiters × submissions × minutes saved × price)

### Takeaway
Under stated assumptions, the US agency submission-filler opportunity is about $30–90M ARR at full penetration, and India bench sales adds about $5–25M. A realistic early-stage obtainable revenue is $1–5M ARR. This is a niche-but-real B2B wedge, with value per seat roughly 10x a plausible price.

### Cited inputs
- Submissions: 8–15/week per recruiter (mid-volume) — [Saply](https://www.saply.ai/blog/how-to-measure-recruiter-performance/)
- Manual submission 20–45 min, automated 4–10 min — [Bullhorn/ManpowerGroup](https://www.bullhorn.com/customers/manpowergroup-vms-sync/); [Staffing Engine](https://staffingengine.ai/10x-team-productivity-protect-your-data-and-reduce-manual-tasks-by-up-to-90-with-staffing-enginegpt/); [Saply](https://www.saply.ai/blog/vendor-management-system-staffing/)
- HR specialist median wage $72,910 (about $35/hr) — [BLS](https://www.bls.gov/ooh/business-and-financial/human-resources-specialists.htm)
- Seat-price anchors: Ceipal $25 and Bullhorn $99–165 — [Capterra](https://www.capterra.com/p/226634/CEIPAL-ATS/pricing/); [Bullhorn](https://www.bullhorn.com/small-agency-software/pricing/)
- US firms about 22–26k — [IBISWorld](https://www.ibisworld.com/industry-statistics/number-of-businesses/employment-recruiting-agencies-united-states/); [Altline/ASA](https://altline.sobanco.com/staffing-recruitment-statistics/)

### Inferences (the model; all multipliers below are assumptions unless cited above)
- **Value per US seat.**
  - 12 submissions/wk × 12 min saved = 144 min/wk, about 2.4 hr/wk, about 10 hr/month.
  - At about $35–45/hr loaded, that is about $350–450/month of recruiter time per seat.
  - The faster speed to submit also plausibly improves fill rate (Bullhorn's Jacobsen claim of 5x, vendor-sourced).
  - Also add onboarding paperwork (I-9 Section 1 is completed by the candidate, plus background-check consent forms and client onboarding portals). This is a second use case per placement, not sized here.
- **US TAM.** 60k–150k target seats (assumption) × $40/seat/month × 12 = **about $29M–72M ARR**. At $50/seat, about $36M–90M.
- **India bench sales / US-IT recruiters.** 30k–150k seats (assumption, no source) × $10–15/month × 12 = **about $4M–27M ARR**. Indian vendors are price-sensitive: Ceipal's $25 sets the ceiling for a full ATS.
- **Obtainable in 2–3 years.** 2–5% penetration gives about $1–5M ARR. Faster with a channel partner such as an ATS marketplace.
- **Sensitivity.** The swing factors are minutes saved (10 vs 20) and the share of recruiters submitting into portals. Validate both in 10–15 customer interviews with time-stamped workflow observation.

### Gaps
- Every seat count above rests on assumptions. Validate with LinkedIn Sales Navigator title counts ("bench sales recruiter," "technical recruiter" at staffing firms, US vs India). These were not run.

## 6. Job-seeker side: volume update (US and India) for B2C sizing

### Takeaway
Application volume per seeker is high and rising as postings shrink. Per-person figures (100–250 applications per search) come only from blogs and auto-apply vendors. I found nothing new and credible on job-seeker willingness to pay since the prior report.

### Cited Findings
- **US Class of 2026.** 23 applications per full-time job, up 8% from 20.8 (per a university career blog citing Handshake). — [CWU Career Services, Feb 2026](https://careerservices.cwu.edu/blog/2026/02/06/what-2025-taught-us-about-the-labor-market/)
- **Handshake trends.** Postings fell more than 16% from Aug 2024 to Aug 2025, and applications per role rose 26%. — [Business Insider JP on Handshake data](https://www.businessinsider.jp/article/2509-handshake-data-shows-decrease-job-postings/)
- **Handshake sentiment.** Over 60% of 2,440 Class of 2026 students said they were pessimistic. — [CNBC Select](https://www.cnbc.com/select/class-of-2026-hiring-stats-and-ai-trends/)
- **Indeed Hiring Lab, Apr 2026.** "New grads looking for work: the struggle is real." — [Hiring Lab](https://hiringlab.org/2026/04/23/new-grads-looking-for-work-the-struggle-is-real)
- **India, Unstop survey.** Of more than 37,000 students surveyed in Jan–Feb 2026, about 84% of undergrads, about 85% of engineering students, and 74% of MBA students had no campus offers. — [Particle summary](https://particle.news/story/employers-shift-to-ai-and-sector-skills-as-most-indian-graduates-lack-offers)
- **India, Naukri listings.** Fresher-open Naukri tech listings drew a median of 1,788 applicants each (scrape of 797 listings, Dec 2026). — [DEV Community](https://dev.to/thirdwatch/india-job-market-in-data-797-naukri-tech-listings-2026-5hh4)
- **India, per-seeker estimates (weak).** 120–250 applications per seeker in 2026, from blogs with no primary survey. — [myjobb.ai](https://myjobb.ai/blog/how-many-jobs-apply-per-day-india); [autoapplyjobs.in](https://autoapplyjobs.in/blog/naukri-jobspeak-hiring-trends-fresher-guide)
- **Naukri application cap.** Reportedly 50/day and 150/month (vendor claim, not verified with Naukri). — [autoapplyjobs.in](https://autoapplyjobs.in/blog/naukri-jobspeak-hiring-trends-fresher-guide)
- **Naukri JobSpeak.** Hiring up only 2% in Oct–Nov 2026. — [CapitalVia](https://www.capitalvia.com/insights/naukri-jobspeak-index/)

### Inferences
- In India, most applications go through platforms (Naukri's 1-click apply, campus portals), which reduces form-filling pain. The pain concentrates on company career sites (Workday/Taleo-style) and government or PSU forms. The India B2C sweet spot is probably off-campus drives and external career-site forms, not Naukri itself.
- Naukri's caps and 1-click apply limit the value of an auto-filler on Naukri itself.

### Gaps
- No primary 2026 survey of applications per seeker in the US or India.
- No new evidence on willingness to pay since the prior report.
- Not found: campus-placement portal counts (e.g., the number of Indian colleges using Superset or similar).

## 7. Channels

### Cited Findings
- **Bullhorn Marketplace.** 300+ pre-integrated partners, and Bullhorn serves 10,000+ companies. This is a direct listing channel for agency tooling. — [Bullhorn](https://www.bullhorn.com/customer-blog/submit-quality-candidates-faster-by-automating-your-vms-business/)
- **ASA.** The US staffing trade association runs events and publishes industry statistics. — [ASA](https://americanstaffing.net/staffing-industry-statistics/)
- **SIA.** Runs the Largest Staffing Firms lists and research, and its events are where the 214 large firms congregate. — [SIA](https://www.staffingindustry.com/research/research-reports/americas/us-staffing-industry-forecast-september-2026-update)
- **India-US IT staffing vendors.** These hire bench sales recruiters through Dice, Foundit, Glassdoor India, and Weekday, which shows this persona is reachable on those platforms and on LinkedIn. — [Glassdoor India bench sales](https://www.glassdoor.com/Job/india-bench-sales-recruiter-us-staffing-jobs-SRCH_IL.0,5_IN115_KO6,39.htm); [Foundit](https://www.foundit.in/job/senior-bench-sales-recruiter-innovatech-staffing-hyderabad-secunderabad-telangana-37352441)

### Inferences
- **Fastest go-to-market:** direct outreach on LinkedIn to bench-sales leads and owners of small US IT staffing firms that use Ceipal, JobDiva, or Zoho Recruit. Then list on the Ceipal or Bullhorn marketplaces.
- **Mid-market healthcare and light-industrial agencies:** these are VMS-heavy but largely served by Bullhorn VMS Sync. Target the long-tail portals VMS Sync doesn't cover.

### Gaps
- Not identified: specific staffing Slack communities, LinkedIn group sizes, or the requirements and fees for a Ceipal marketplace listing.
