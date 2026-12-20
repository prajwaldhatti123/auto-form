# Form-filling assistant for immigration/visa consultants and education/admissions counsellors (US + India)

Scope: professionals who repeatedly fill visa, immigration and university-application forms for clients. Product idea: browser extension that fills web forms from a reviewed client profile and documents; a human reviews and submits. Research date: December 2026. Older data is flagged with its year. Search budget was limited (~20 queries/fetches), so several numbers are proxies. See the Gaps sections.

## 1. Which forms and portals are filled repeatedly, how long they take, and what goes wrong

### Takeaway
The biggest proven pain is long, session-based **web portals** rather than PDFs. DS-160 is the clearest case: 40+ sections, frequent timeouts, data lost on each timeout, and no edits after submission. US immigration case-management software (Docketwise, eImmigration and similar) already auto-populates USCIS **PDF** forms from questionnaires. The open gap is the web portals those suites do not reach (DS-160/DS-260 on CEAC, USCIS online filing, IRCC, university portals). Several small Chrome extensions already target exactly that gap.

### Cited Findings
- DS-160 must be completed and submitted electronically on the State Department's CEAC site, which shows a CAPTCHA. — [Wikipedia: Form DS-160](https://en.wikipedia.org/wiki/Form_DS-160); [CEAC DS-160](https://ceac.state.gov/genniv/)
- A submitted DS-160 cannot be edited. If it contains errors, a new DS-160 must be started. — [Wikipedia: Form DS-160](https://en.wikipedia.org/wiki/Form_DS-160)
- An immigration attorney's blog describes a DS-160 trial run with a paralegal and a tech-savvy client. The session timed out six times, losing data each time, and the form took "several hours" against the State Department's 75-minute estimate. (The blog is old, c. 2010.) — [Nation of Immigrators](https://www.nationofimmigrators.com/2010/04/immigration-quantum-leaping-and-lying-the-ds-160-visa-application/)
- Forum users report being "stuck in a loop of filling out all the info, having it time out and expire." Workarounds include saving and exiting before the timeout warning, and keeping answers in a text file to copy and paste, because opening another tab caused errors. — [VisaJourney: DS-160 keeps timing out](https://www.visajourney.com/forums/topic/824965-ds-160-keeps-timing-out-driving-me-insane); [VisaJourney: constant session timed out](https://visajourney.com/forums/topic/706649-constant-session-has-timed-out); [Immihelp forum](https://www.immihelp.com/forum/usa-business-visa/169329-ds160-application-keeps-timing-out)
- A Chrome extension exists only to remind users to save before the US visa site times out. This is direct evidence that the timeout pain is common enough to build a product for. — [Chrome Web Store: US Visa Site Timeout Reminder](https://chrome.google.com/webstore/detail/us-visa-site-timeout-remi/gcjbgpkmhfjkebjmkckcpjmeffahlkli)
- The FillVisa blog (a free DS-160 autofill vendor) describes DS-160 as "40+ sections" where "a mistake can mean starting over." — [FillVisa blog (via reader)](https://hn.jakechampion.name/reader/https://blog.fillvisa.com/why-the-us-embassy-cancelled-2000-visa-appointments-and-what-it-means-for-ds-160-applicants/)
- Incomplete DS-160 forms have led to US visa appointment delays and denials in India (2023). — [Business Standard](https://www.business-standard.com/finance/personal-finance/incomplete-ds-160-form-leads-to-visa-appointment-denial-what-is-this-form-123111400472_1.html)
- Form I-485 burden estimate: 6.5 hours per response, with 697,811 estimated respondents (Federal Register, June 2015, so dated). — [LexisNexis summary of 80 FR 123](https://lexisnexis.com/community/amp-insights/132/feds-guesstimate-6-5-hours-will-be-needed-to-complete-new-green-card-form)
- USCIS volumes: about 1.1 million I-765 receipts in Q3 FY2025 alone. USCIS processed over 1 million I-130 petitions in FY2025. Total backlog was about 11.5 million pending cases (Q3 FY2025). — [VisaVerge I-765 Q2 FY2025](https://www.visaverge.com/uscis/fy-2025-q2-employment-authorization-landscape-for-form-i-765/); [Manifest Law I-130 FY2025](https://manifestlaw.com/blog/immigration/news/i130-approval-rates-backlog-in-fy-2025); [VisaVerge backlog](https://www.visaverge.com/uscis/uscis-q3-fy2025-backlog-reaches-11-5-million-pending-cases/)
- Docketwise users value client questionnaires that auto-populate forms. One G2 reviewer still says, "I wish it pre-populated the forms with more information… we have more information in the system that gets left out of the forms." Reviewers who use Docketwise alongside MyCase or PracticePanther describe duplicate systems and data that does not sync. — [GetApp Docketwise](https://www.getapp.com/legal-law-software/a/docketwise/); [G2 8am DocketWise reviews](https://www.g2.com/products/8am-docketwise/reviews); [Capterra Docketwise reviews](https://capterra.com/p/172490/Docketwise/reviews/)
- India study abroad: Meritto's study-abroad CRM covers enquiry capture, counselling, applications, documents, payments and visa-stage tracking. No source confirmed that it autofills third-party university portals. Salesforce claims applicants "never have to enter the same information twice," but only on the institution's own portal. — [Meritto](https://www.meritto.com/study-abroad-education-consultant-crm-software); [Salesforce](https://www.salesforce.com/in/education/recruitment-admissions-software/)

### Inferences
- The wedge is **web portals with long sessions and repeated biographic data**: DS-160 and DS-260 (often several per family), USCIS online filing, IRCC, ImmiAccount, VFS and BLS forms, and university portals. PDF auto-population is already commoditised inside the US immigration suites.
- Time saved per DS-160 by a practitioner who already holds the client data is plausibly 30–60+ minutes. That is the 75-minute official estimate versus multi-hour real-world reports. This is an estimate, not a measured figure.
- Error prevention may sell better than time saved: a wrong DS-160 means starting over, and incomplete forms cause appointment denials.

### Gaps
- No current USCIS burden-hour figures for I-130 or I-765 were found. The PRA section of each form's instructions on uscis.gov would give them.
- No measured time per application for Indian agents filling university portals such as UCAS or Canadian and Australian university portals. Customer interviews or a time-and-motion test are needed.
- Pain on Indian portals (Passport Seva, OCI, VFS/BLS forms, IRCC, ImmiAccount) was not researched in depth.
- No Reddit-specific threads were retrieved. The evidence comes from VisaJourney, Immihelp, G2 and Capterra.

## 2. How many practitioners exist, and their volume

### Takeaway
- **US immigration law:** about 18,000+ AILA attorney members, plus at least as many paralegals (unquantified). This is the most countable, highest-WTP segment.
- **India study-abroad agents:** large but uncounted and fragmented. The only public anchor is 230+ agencies partnered with Australian universities. Demand is shrinking: study departures fell from 908k (2023) to 626k (2025).
- **US independent educational consultants (IECs):** small (~2,800 IECA members in 2017). They mostly do not fill applications themselves (see section 5).

### Cited Findings
- AILA: 18,000+ US lawyers plus 2,000+ international attorneys, paralegals and law students (membership page). The 2025 media kit says "over 16,000 members." — [AILA membership](https://www.aila.org/membership); [AILA 2025 Media Kit](https://aila.org/aila-files/88EFEDD8-8119-469B-B2B6-105835F39793/2025-AILA-Media-Kit_final.pdf)
- BLS: 404,900 paralegal and legal-assistant jobs in 2025 across all practice areas, 74% in legal services. Median wage $62,890 (May 2025). BLS has no immigration-specific breakdown. — [BLS OOH Paralegals](https://www.bls.gov/ooh/legal/paralegals-and-legal-assistants.htm)
- IECA: more than 2,800 members (2017). An older IECA FAQ estimated about 1,500 full-time IECs nationally (c. 2010). IBISWorld's broad "Education Consultants" category counts 105,678 US businesses and 137,395 employees in 2025, but this is far broader than college admissions. — [IECA 2017 PDF](https://www.iecaonline.com/wp-content/uploads/2017/10/IECA-college-admision-iec.pdf); [IECA FAQ](https://www.iecaonline.com/?p=1645); [IBISWorld](https://www.ibisworld.com/united-states/number-of-businesses/education-consultants/5844/)
- MEA: 1.8 million+ Indian students abroad in 2025 across 153 countries, about 1.254M of them in higher education. University enrolments fell 5.7% from 1.33M in 2024. — [ICEF Monitor](https://monitor.icef.com/?p=46672); [NewsBytes / MEA](https://www.newsbytesapp.com/news/india/nearly-19l-indian-students-studying-abroad-in-2025-mea/tldr)
- Bureau of Immigration departures for study: 908k (2023), 770k (2024), 626k (2025), a 31% drop over 3 years. — [Business Standard](https://www.business-standard.com/immigration/indian-students-going-abroad-fall-31-in-3-years-as-visa-rules-tighten-126021200374_1.html)
- Indian enrolment in the US is about 352k (Feb 2026), down 6.9%. Canada hosts the most (427,085). — [Free Press Journal](https://www.freepressjournal.in/amp/education/study-abroad/indian-student-enrolments-in-us-drop-69-to-352-lakh-by-feb-2026-amid-visa-curbs); [ICEF Monitor](https://monitor.icef.com/?p=46672)
- The PIE News reports a 30–40% year-on-year decline in the consultancy market and that many consultancies, especially in Kerala, have shut or scaled back. — [The PIE News](https://thepienews.com/shift-beyond-big-four-evident-as-indian-student-demand-holds-up-amid-reset/)
- Australian universities work with 230+ Indian agencies, about 150 of them with two or more institutions (Jan 2024). The sector is "fragmented" with many "mom-and-pop, pop-up agencies" acting as both education and immigration agents (2023). — [The PIE News: India agents](https://thepienews.com/india-agents/); [The PIE News: dishonest players](https://thepienews.com/dishonest-players-in-india-are-damaging-industry-reputation/)
- "73% of Indian students who go abroad use an education consultant." This comes from a Medium post and is unverified. — [Medium](https://medium.com/@agarwalakshat2018/73-of-indian-students-who-go-abroad-use-an-education-consultant-f108718c07da)
- The US Embassy in India named 30+ visa and passport agents, mostly in Punjab and Haryana, during its bot crackdown (Mar 2025). This points to a large informal visa-agent layer. — [Business Today](https://www.businesstoday.in/amp/nri/visa/story/zero-tolerance-for-agents-fixers-us-embassy-cancels-2000-visa-appointments-made-by-bots-469535-2025-03-26)

### Inferences
- The US immigration seat pool is probably about 30k–40k form-filling seats: 18k attorneys plus roughly one paralegal or assistant per attorney. The 1:1 ratio is an assumption.
- India: about 626k study departures × 50–73% agent use gives about 310k–460k agent-assisted students a year. At an assumed 4–8 portal applications each, that is roughly 1.2M–3.7M university portal applications a year, plus one visa form per student. The applications-per-student figure is an assumption.

### Gaps
- No headcount of Indian study-abroad agents or counsellors was found. The British Council certified-agent list and ICEF/AIRC rosters exist, but totals were not retrieved.
- No count of Indian visa or immigration consultants, or of travel agents who file DS-160s for clients.
- No count of US immigration paralegals or BIA-accredited representatives.
- No source for clients per practitioner per year.

## 3. What they pay for software today

### Takeaway
US immigration firms already pay about **$55–$140 per user per month** for case management with PDF form auto-population, so a $20–50 per seat add-on for web portals fits existing budgets. Indian agents pay for CRMs (Meritto, LeadSquared, ExtraaEdge). Indian price points were not found. Credence values the whole India consulting market at only about **$538M (2025)**, 57% of it university commissions, which suggests low per-seat software budgets.

### Cited Findings
- Docketwise: Basic $69/user/mo annual ($79 monthly), Pro $89/$99, Advanced $109/$119. Aggregators list $59–$140. — [Docketwise support pricing](https://support.docketwise.com/en/articles/4731752-docketwise-pricing); [Capterra](https://www.capterra.com/p/172490/Docketwise/pricing/); [Software Advice](https://www.softwareadvice.com/legal/docketwise-profile)
- eImmigration (Cerenade): Starter $55, Essentials $82, Complete $100 per user/month, with no per-case fees. Nonprofits get 50% off on annual plans. — [Capterra eImmigration pricing](https://www.capterra.com/p/250619/eIMMIGRATION/pricing/)
- Other immigration tools: ImmigrationTracker from $35/user/mo. MigraTrack $27/mo flat for 1 user and a 50-client cap. Neostella/ImmiBox from $175/user. — [Capterra ImmigrationTracker](https://www.capterra.com/p/208858/Immigration-Tracker/); [Capterra MigraTrack](https://www.capterra.com/p/10046838/MigraTrack/); [G2 ImmiBox](https://www.g2.com/products/immibox/pricing)
- India overseas-education consulting market: $537.7M (2025), forecast $963M by 2035 (about 6% CAGR). University commissions make up 57% of value, with partners paying about 10% of first-year tuition. This is a commercial report and should be treated as indicative. — [Credence Research](https://www.credenceresearch.com/report/india-overseas-education-consulting-market)
- Indian applicants reportedly pay agents ₹30,000–35,000 per person for US visa interview slots. This shows how much the agent layer earns per visa client. — [Deccan Herald](https://www.deccanherald.com/india/locked-out-indian-travellers-battle-bureaucracy-bots-3545654); [Business Today](https://www.businesstoday.in/amp/nri/visa/story/zero-tolerance-for-agents-fixers-us-embassy-cancels-2000-visa-appointments-made-by-bots-469535-2025-03-26)

### Existing web-portal autofill competitors (direct competition)
- **VisaKwik**: a B2B Chrome extension for visa agencies and travel companies. Fills DS-160 and other embassy forms from pre-validated traveller data and claims a 70% cut in processing time. — [Chrome Web Store](https://chromewebstore.google.com/detail/aplkhpmdhgnkikekjgfnjpapblhicfkl)
- **Toorey**: for immigration attorneys. Covers DS-160, DS-260 and several USCIS forms, can pause and resume, and can import case data from Excel. — [Chrome Web Store](https://chromewebstore.google.com/detail/toorey-immigration-form-a/ljehjeknnppboohjpgpoklieacjpndee)
- **FastVisa Autofill Assistant**: free companion to the FastVisa case platform; DS-160 only. — [Chrome Web Store](https://chromewebstore.google.com/detail/fastvisa-autofill-assista/ekjcjlbjbgjjgkbnhdpjelajemipomin)
- **LollyLaw Extension**: DS form filling for LollyLaw case-management users (about 115 users). **Prima.Law**: DS-160/DS-260 autofill listed as "coming soon." — [LollyLaw](https://chromewebstore.google.com/detail/lollylaw-extension/mhgoehnahhnblfocbhcdpfkoijfncppd); [Prima.Law](https://chromewebstore.google.com/detail/primalaw/fnflcgnfablejmjbjiflbpjadpopnfgo)
- **FillVisa**: a free, client-side DS-160 autofill for individual applicants. — [FillVisa blog](https://hn.jakechampion.name/reader/https://blog.fillvisa.com/why-the-us-embassy-cancelled-2000-visa-appointments-and-what-it-means-for-ds-160-applicants/)

### Inferences
- Case-management vendors are bundling DS-160 extensions (LollyLaw, FastVisa, Prima.Law). Expect web-portal autofill to become a feature of the suites, which squeezes a standalone tool. A standalone product needs breadth: many portals, including India and Canada; AI field-mapping for arbitrary forms; and integrations that import from Docketwise or Clio rather than compete with them.

### Gaps
- INSZoom/Mitratech, LawLogix, Imagility and Clio add-on pricing was not found (mostly quote-based).
- Meritto, LeadSquared and ExtraaEdge per-seat prices, and agent-platform economics (ApplyBoard, Leverage Edu, which submit applications for partner agents), were not retrieved.
- Pricing for VisaKwik and Toorey was not retrieved.

## 4. Do portal terms prohibit automated filling? CAPTCHA and anti-bot issues

### Takeaway
Regulators have cracked down on **appointment-scheduling bots** that hoard slots, not on client-side autofill of an applicant's own form. A human-in-the-loop extension that fills the page in the user's browser and leaves submission to the human sits on the safer side of that line. However, no official CEAC or IRCC wording explicitly permitting or forbidding autofill was found. Any product must never touch scheduling or solve CAPTCHAs.

### Cited Findings
- In March 2025 the US Embassy in India cancelled about 2,000 visa appointments booked by bots, declared "zero tolerance for agents and fixers," and named 30+ agents. — [Scroll](https://scroll.in/latest/1080720); [Tribune India](https://www.tribuneindia.com/news/world/zero-tolerance-for-agents-and-fixers-us-cancels-over-2k-visa-appointments-by-bots)
- VFS says governments control appointment availability. A May 2026 EU inspection flagged complaints about black-marketing of VFS appointment slots, including in India. — [Business Today](https://www.businesstoday.in/amp/nri/visa/story/vfs-global-faces-eu-questions-inside-zubin-karkarias-visa-services-empire-533847-2026-05-29); [Newswire.lk](https://www.newswire.lk/2026/05/29/vfs-global-under-scrutiny-after-eu-inspection-reports/)
- The US Travel Docs (scheduling) terms include a "Prohibited conduct" section, but its text was not retrieved. — [ustraveldocs terms](https://www2.ustraveldocs.com/np/np-main-terms-conditions.asp)
- IRCC terms say Government of Canada terms also apply, and no automation clause was retrieved. By analogy, the CRA's account terms prohibit "scripts, robots, crawlers or automated query programs." IRCC representatives may hold only one portal account and may not create client accounts on a client's behalf. — [IRCC terms](https://www.canada.ca/en/immigration-refugees-citizenship/corporate/terms-conditions.html); [CRA terms](https://www.canada.ca/en/revenue-agency/services/e-services/cra-login-services/terms-conditions-use.html); [IRCC rep portal guide](https://www.canada.ca/en/immigration-refugees-citizenship/corporate/partners-service-providers/authorized-paid-representatives-portal/user-guide.html)
- Common App terms make the account holder "entirely responsible" for all activity in the account, whether or not they personally performed it. The Advisor role "does not allow users to complete and submit forms." Cornell lists inappropriate third-party help as unacceptable. (Wording quoted via an agency blog; Common App pages were not fully retrieved.) — [GradPilot](https://gradpilot.com/news/education-agent-us-college-application-rules); [Common App terms](https://CommonApp.org/terms-of-use); [Cornell admissions](https://admissions.cornell.edu/node/2736)

### Inferences
- Positioning should be "assisted typing on your own session, human reviews and submits," with no scheduling, no CAPTCHA solving, and no bulk or headless submission. That separates the product from the bots regulators are targeting.
- The reputational risk is highest in the Indian visa-agent segment, where enforcement is active. Selling to licensed US immigration firms and registered Canadian (CICC) consultants carries lower risk.

### Gaps
- Exact automation clauses in the CEAC/DS-160, USCIS online account, IRCC portal, UCAS and VFS terms were not retrieved. Legal review is needed.

## 5. Channels to reach them, plus segment fit

### Takeaway
Rough segment priority: (1) US immigration firms (AILA, paralegal communities, integration marketplaces); (2) Indian visa and travel agents, plus Canada/Australia migration consultants, for DS-160, IRCC and ImmiAccount; (3) Indian study-abroad agencies, which have high volume but low WTP and a shrinking market; (4) US IECs, a poor fit because norms discourage consultants from completing applications.

### Cited Findings
- AILA has 18,000+ members, a media kit and paid advertising, and holds an annual conference. — [AILA 2025 Media Kit](https://aila.org/aila-files/88EFEDD8-8119-469B-B2B6-105835F39793/2025-AILA-Media-Kit_final.pdf)
- Distribution through the Chrome Web Store already works for competitors (VisaKwik, Toorey, LollyLaw). — see section 3 links
- India agent channels: the British Council Agents & Counsellors database and certification, the Australian university agent-partner lists (230+ agencies), and the agent bodies AAERI and the Acumen agent survey. — [British Council agent database](https://www.britishcouncil.org/education/agents-counsellors/database); [The PIE News](https://thepienews.com/india-agents/); [AAERI/Acumen report](https://issuu.com/sannam_s4/docs/aaeri_report_digital)
- The CRMs (Meritto, LeadSquared, ExtraaEdge, Salesforce) already sell to Indian study-abroad consultancies and are potential integration or reseller partners. — [LeadSquared](https://www.leadsquared.com/crm-for-overseas-education/); [Meritto](https://www.meritto.com/study-abroad-education-consultant-crm-software)

### Bottom-up estimate (assumptions are flagged; not sourced facts)

| Segment | Units | Assumed price | Annual revenue pool |
|---|---|---|---|
| US immigration firms (seats) | ~18k attorneys (sourced) + ~1:1 support staff (assumption) ≈ 30–40k seats | $25–40 per seat/mo (below the $55–119 suites) | **$9M–19M/yr** |
| India study-abroad (per application) | 626k departures (sourced) × 50–73% agent use (73% unverified) × 4–8 portals (assumption) ≈ 1.2–3.7M applications | ₹50–100 (~$0.6–1.2) per filled application | **~$0.7M–4.4M/yr** |
| India visa/travel agents (DS-160 etc.) | Unknown count. India is among the largest US NIV markets, but no volume was retrieved. | Per-form or ₹1–2k/seat/mo | Unknown. Needs data. |
| US IECs | ~2,800 IECA members (2017) | $15–30/mo | <$1M/yr, and a weak fit |

Time saved (assumption): at 30–60 minutes per web portal form, a US paralegal at about $30/hr fully loaded (BLS median $62,890 ÷ ~2,080 hrs) saves $15–30 per DS-160. A firm filing 20+ portal forms a month would recover a $40 seat price many times over. — wage basis: [BLS](https://www.bls.gov/ooh/legal/paralegals-and-legal-assistants.htm)

### Inferences
- The US immigration segment has a clear but modest serviceable market (around $10–20M/yr), with established WTP and identifiable buyers. It is a good beachhead but crowded by suite-bundled extensions.
- India study-abroad offers volume but small dollar value and a 30–40% contracting market. A per-application or usage-based price fits better than seats.
- Admissions in the US is constrained by norms and terms: students are expected to own and complete their Common App.

### Gaps
- No data on WhatsApp or Telegram groups for Indian agents.
- No conference list or pricing for ICEF India or AAERI events was retrieved.
- Clients per practitioner and forms per client are unvalidated. Five to ten customer interviews per segment are needed before relying on the bottom-up estimate.
