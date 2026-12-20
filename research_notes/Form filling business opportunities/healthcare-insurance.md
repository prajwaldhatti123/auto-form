# Form-Filling Assistant: Healthcare Administration and Insurance (US primary, India secondary)

The product idea is a browser extension. It fills web portal forms from source data the user has reviewed, and a person always clicks submit. These notes are current as of December 2026; older data is flagged. Any figure without a source is labelled **[assumption]** or appears under Gaps or Inferences.

---

## 1. Pain points: time per form, volume, error cost (US healthcare)

### Takeaway
Prior authorization (PA) is the largest and best-documented pain. AMA data shows about 39 to 40 PAs per physician per week, taking about 13 hours of physician and staff time. Each request takes 15 to 90+ minutes, and most practices work in 7 or more different payer portals each week. Portal fragmentation, with a different field order and login on every payer, is exactly the re-keying a browser-side filler handles.

### Cited Findings
**Prior authorization: volume and time**
- AMA's latest physician survey (1,000 physicians: 600 specialists and 400 primary care; fielded December 2025) reports about 40 PA requests per physician per week and about 13 hours of physician and staff time per week. 40% of physicians have staff who work only on PA. 94% say PA contributes to burnout. 26% report that PA led to a serious adverse event for a patient. — [AMA press release](https://www.ama-assn.org/press-center/ama-press-releases/ama-survey-prior-authorization-reform-pledge-falls-short-physicians); [AMA: only 1 in 3 doctors trusts insurers' promises](https://www.ama-assn.org/practice-management/prior-authorization/only-1-3-doctors-trusts-insurers-prior-authorization)
- The AMA's figures vary between publications: the 2024 survey gave 39 PAs and about 13 hours, and another AMA piece cites 37 PAs and 16.4 hours. — [AMA: Survey quantifies time burdens](https://ama-assn.org/practice-management/sustainability/survey-quantifies-time-burdens-prior-authorization); [AMA: nearly 40 PAs a week](https://ama-assn.org/practice-management/prior-authorization/fixing-prior-auth-nearly-40-prior-authorizations-week-way)
- About one-third of physicians say their PA requests are often or always denied. — [AMA](https://www.ama-assn.org/press-center/ama-press-releases/ama-survey-prior-authorization-reform-pledge-falls-short-physicians)
- MGMA: 35% of medical groups spend 35 minutes or more on an average PA request, and nearly 5% spend 91 minutes or more. 60% say at least three employees are involved in completing one request. — [MGMA: Prior authorization landscape in 2025](https://www.mgma.com/articles/the-prior-authorization-landscape-in-2025)
- MGMA 2026 Regulatory Burden Report: 40% of practices employ 3 or more full-time administrative staff per physician to handle payer rules, PA, audits and quality reporting. — [MGMA 2026 Reg Burden Report (PDF)](https://www.mgma.com/getkaiasset/8c7263b8-882d-4f6a-8d6c-48180fba72c9/MGMA%202026%20Reg%20Burden%20Report%20.pdf); [Physicians Practice summary](https://www.physicianspractice.com/view/regulatory-burden-reaches-near-universal-levels-at-medical-practices-mgma-report-finds)
- An MGMA poll from 2026 found fewer than 1 in 10 practices see faster PA turnaround. — [MGMA Stat](https://www.mgma.com/mgma-stat/fewer-than-1-in-10-see-prior-auth-turnarounds-faster); [Physicians Practice, Sept 2026](https://www.physicianspractice.com/view/prior-authorization-turnaround-slower-2026-mgma-poll)
- Cost per PA: a JAMA Dermatology study of 11 clinics found an average of $15.80 per biologic PA request. A summary of drug PAs puts them at 15 to 64 minutes and $15 to $63 each. — cited via [MGMA/AJMC search summary](https://ajmc.com/view/prescription-drug-prior-authorization-costs-to-pharmacies-and-physicians)

**Portal fragmentation (the core fit for a browser filler)**
- MGMA Stat poll, March 2026: 61% of practices say staff access 7 to 10 payer portals per week (35%) or 11 or more (26%). MGMA notes that PA submission, appeals and plan-specific documentation "still frequently route staff back to individual payer portals." — [MGMA Stat: How many payer portals is too many](https://mgma.com/mgma-stat/how-many-payer-portals-is-too-many-most-practices-already-know-their-answer)
- There is no US PA standard, so each payer runs a different workflow. An example from a vendor: UHC asks for CPT first and then diagnosis, while Cigna reverses the order. (This is vendor marketing.) — [Skyvern blog (Mar 2026)](https://skyvern.com/blog/automate-healthcare-prior-authorization-insurance-portals)

**Eligibility checks (CAQH Index)**
- 2023 CAQH Index: an eligibility check costs providers about $2.00 through the HIPAA electronic standard and about $4.00 through a health plan portal. (Older data.) — [CAQH Index 2023](https://www.caqh.org/hubfs/drupal/2024-01/CAQH_IndexReport_2023_FINAL.pdf)
- Specialists and behavioral providers spent about $10 more per manual transaction than generalists in 2022. — [CAQH 2023 Provider Specialty Issue Brief](https://www.caqh.org/hubfs/CAQH%20Insights_2023%20Index%20Report_Provider%20Specialty%20Issue%20Brief_Final.pdf)
- In dental, eligibility and benefit verification spending rose 15% to $2.1B. The CAQH Index attributes part of the rise to the growing cost of doing these checks through portals. — [ADA News, Mar 2025](https://adanews.ada.org/ada-news/2025/march/benefit-verification-drives-increased-administrative-spending-in-dental-offices/)

**CAQH Index: manual vs electronic (2025 Index, released 2026)**
- The industry avoided $258B in administrative cost, up 17%. A further $21B in savings is still possible through more automation. The data comes from 600+ organizations covering 63% of insured lives. — [CAQH blog](https://www.caqh.org/blog/2025-caqh-index-shows-u.s.-healthcare-avoided-258-billion-and-accelerated-automation-interoperability-and-ai-adoption); [AJMC, May 2026](https://www.ajmc.com/view/caqh-index-finds-20-billion-in-cost-savings-opportunities)
- Electronic adoption for medical PA rose from 31% (2023 Index) to 40% (2025 Index). Using X12 278 instead of fax, mail or email saves providers about 15 minutes per PA, a $461M savings opportunity. The 2024 Index had said 14 minutes and $515M. — [CAQH 2025 Executive Report](https://index.caqh.org/hubfs/Index/CAQH_IndexReport_2025_Executive%20Report_v6.pdf); [CAQH 2024 Index](https://www.caqh.org/hubfs/Index/2024%20Index%20Report/CAQH_IndexReport_2024_FINAL.pdf)
- Note: the CAQH Index usually counts portal use as "partially electronic", not manual. A portal-filling tool lowers the cost of that partially electronic bucket and does not move transactions into the fully electronic X12 bucket.

**Credentialing and enrollment**
- Manual payer enrollment takes about 4 to 8 uninterrupted hours per provider per payer, covering enrollment, CAQH profile upkeep, payer calls and similar work. This figure comes from a webinar by a vendor, MedTrainer. — [MedTrainer](https://medtrainer.com/?p=40340)
- Elapsed time runs about 180 days from document collection to enrollment by one estimate, and 30 to 120 days depending on the payer by another. — [Carepatron](https://www.carepatron.com/blog/how-much-does-credentialing-cost); [Upwork listing](https://www.upwork.com/services/product/admin-customer-support-credentialing-provider-enrollment-end-to-end-solutions-2049860740809819242)
- Outsourced credentialing costs about $100 to $300 per payer per provider, or $2,500 to $5,000 for full initial credentialing. — [Carepatron](https://www.carepatron.com/blog/how-much-does-credentialing-cost); [Medwave](https://medwave.io/category/medical-credentialing-cost/)
- CAQH ProView (now DataSpring's Provider Data Portal) is free for individual providers, so the cost is staff time. — [Carepatron](https://www.carepatron.com/blog/how-much-does-credentialing-cost)

### Inferences
- If a filler cut keying time by 20 to 30% of the 13 hrs/week, it would save about 2.6 to 3.9 hrs per physician-equivalent per week. At BLS medical-secretary wages of about $20.85/hr (2023 OES), that is about $55 to $80/week, or $2.8k to $4k/yr per physician. That value supports roughly $30 to $100 per seat per month.
- Credentialing fits a filler well. The same provider profile (NPI, licenses, DEA, malpractice, work history) is re-entered into CAQH, PECOS, Medicaid portals and payer forms. It is low-frequency, high-field-count, and paid at $100 to $300 per payer-application when outsourced.
- Denials and PA outcomes depend mostly on clinical documentation and medical-necessity criteria. A filler reduces keying time and typos but probably does not change approval rates. Do not sell it as reducing denials without evidence.

### Gaps
- No public split of PA time between data entry and the rest (finding criteria, gathering records, phone follow-up). Customer interviews are needed to size the share a filler can actually remove.
- I found no 2025 per-transaction manual eligibility cost. Becker's lists $8.77 for eligibility in a CAQH list, with the year unclear, so it is not used here ([Becker's](https://www.beckershospitalreview.com/finance/what-8-manual-tasks-cost-the-healthcare-industry-per-transaction/)).
- Reddit (r/medicalbilling) threads did not surface in search, so I have no quotes from practitioners.
- I did not find time data for DME or home-health paperwork (CMNs, face-to-face, plan of care) or for patient-intake re-entry between the EHR and portals.

---

## 2. Bottom-up market size (US healthcare, US insurance agencies, India)

### Takeaway
The realistic US healthcare seat pool for a portal filler is about 250k to 450k admin seats. At $30 to $60 per seat per month, the serviceable market is about $90M to $320M/yr. US independent P&C agencies (about 37k) add about $50M to $150M/yr. India is large in volume (36k PM-JAY hospitals, about 31 lakh insurance agents) but its willingness to pay is low, roughly $5M to $15M/yr serviceable. This is a niche-tool business; it is not venture-scale unless it expands into agents or workflow.

### Cited Findings (inputs)
- BLS: medical secretaries and administrative assistants number about 749,500 nationally (May 2023 OES), with a mean wage of $43,380 ($20.85/hr). The OOH shows about 850k (year unclear). — [BLS OES 43-6013 (2023)](https://www.bls.gov/oes/2023/may/oes436013.htm); [BLS OOH](https://www.bls.gov/ooh/office-and-administrative-support/secretaries-and-administrative-assistants.htm)
- Of those, about 241,900 work in offices of physicians, with a mean wage of $41,440. The reference year is not confirmed. — [BLS OES current](https://www.bls.gov/oes/current/oes436013.htm)
- Medical records specialists, the occupation that includes coders and billers: 194,800 jobs in 2024, median wage $50,250, about 14,200 openings per year. — [BLS OOH](https://www.bls.gov/ooh/healthcare/medical-records-and-health-information-technicians.htm)
- Physician group practices: Definitive Healthcare counts 395,000+ active groups (January 2025, where one group can have several sites). VerticalIQ counts about 204,617 under NAICS 621111. — [Definitive HC](https://www.definitivehc.com/resources/healthcare-insights/number-physician-group-practices-by-state); [VerticalIQ](https://verticaliq.com/?p=3724)
- Only about 36% of practices were independently owned by January 2026. Hospitals and corporates own 63.9%. — [Becker's ASC](https://www.beckersasc.com/?p=103599); [Medical Economics, May 2026](https://www.medicaleconomics.com/view/physician-independence-vanishes-as-corporate-medicine-swallows-up-u-s-health-care)
- US independent P&C agencies: about 39,000 (2024) and about 37,000 (2026 Agency Universe Study). — [Insurance Journal, Oct 2026](https://www.insurancejournal.com/magazines/mag-editorsnote/2026/10/05/887591.htm); [Big I](https://www.independentagent.com/news/big-i-and-future-one-release-2024-agency-universe-findings/)
- NAIC licensed resident producers: 2.3M individuals and 241,756 entities (2022). — [NAIC producer licensing](https://content.naic.org/insurance-topics/producer-licensing)
- India PM-JAY: 36,229 empanelled hospitals (19,483 public, 16,746 private) and 11.69 crore cumulative admissions worth Rs 1.73 lakh crore as of 28 February 2026. A September 2026 report says over 13 crore admissions (not verified against an official release). — [PIB](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2241085); [Daily Pioneer](https://dailypioneer.com/news/pm-jay-facilitated-over-13-crore-hospital-admissions-says-nadda)
- One Pradhan Mantri Arogya Mitra (PMAM) is posted at each empanelled facility and runs the TMS: pre-auth submission, treatment updates and claim filing. — [NHA PM-JAY process flow](https://sha.uk.gov.in/ScannedDocs/WebSite/Uploads/CLAIM_ADJ/pm-jay-process-flow-at-empanelled-hospitals-6-5-19.pdf); [Policybazaar](https://www.policybazaar.com/health-insurance/govt-scheme/arogya-mitra/)
- India individual insurance agents: 31.23 lakh (IRDAI Annual Report 2024-25). POSPs: 8,27,901 (March 2021, old). A vendor claims 20 lakh+ (unverified). — [Outlook Money](https://www.outlookmoney.com/personal-finance/irdai-report-202425-growth-in-savings-health-and-digital-adoption); [PB Partners](https://www.pbpartners.com/generic/current-scenario-of-posp-agent-in-india)

### Bottom-up estimates (all multipliers are **[assumptions]**; the inputs are cited above)
| Segment | Seat pool | Price/seat/mo | Serviceable ARR |
|---|---|---|---|
| US physician-office admin doing payer portal work (PA, eligibility, referrals) | 241.9k med secretaries in physician offices, plus about 40% of 194.8k records/billing specialists, plus outsourced RCM/billing-company staff, giving roughly **250k to 450k** | $30 to $60 | **$90M to $320M** |
| US credentialing/enrollment specialists | No BLS line; assume about 1 per 25 to 50 physicians across about 1M physicians, giving roughly **20k to 40k** | $50 to $150 (or $10 to $25 per application) | **$12M to $70M** |
| US independent P&C agencies (CSRs and producers re-keying into carrier portals) | 37k agencies × 4 to 8 staff, giving **150k to 300k** | $25 to $40 | **$45M to $145M** |
| India PM-JAY PMAMs and private-hospital TPA desks | About 36k facilities × 1 to 3 desk staff, giving **36k to 100k** | ₹500 to ₹1,000 (about $6 to $12) | **$3M to $14M** |
| India POSP/agents quoting across insurer portals | 31 lakh agents, of whom perhaps 5 to 10% are active and digital, giving **150k to 300k** | ₹200 to ₹500 | **$4M to $18M** |

- Plausible early capture (SOM) at 0.5 to 2% of the US healthcare seats is about 1.5k to 9k seats, or roughly $0.6M to $6M ARR. That is a credible bootstrapped or seed path.

### Inferences
- Large health systems (64% of practices) buy enterprise RCM tools through procurement. The realistic beachhead is the ~36% independent practices plus outsourced billing and credentialing firms. Those firms are the best single target, because one firm has many seats doing the same portal work across many clients.
- India's TAM is small in dollars, and many PMAMs are scheme-employed staff using a government system. The opportunity is better as a distribution or experiment ground (TPA desks at private hospitals) than as a revenue base.

### Gaps
- No BLS occupation code exists for credentialing specialists, PA specialists or insurance CSRs by agency type. Those seat counts are assumptions.
- I did not find the number of US medical billing companies (an IBISWorld industry exists, but no firm count surfaced).
- The 2026 Agency Universe Study gives no average staff count per agency.

---

## 3. Existing tools, prices, and whether a cheap browser tool fits

### Takeaway
Enterprise AI and RPA vendors (Cohere, Infinitus, Silna, AKASA, Notable, Thoughtful) sell custom-quoted, mid-market and enterprise deals and do not publish prices. Below them is a crowded layer of browser extensions that already target PA autofill: Magical (free extension, now pivoting to healthcare agents), Timberas (60+ portals), SamaCare CoPilot, MedAutoFill, and PriorAuth for providers. A cheap browser tool fits the small-practice and billing-company gap, but it is not novel. Differentiation has to come from source-document extraction plus review, privacy, and covering credentialing or insurance.

### Cited Findings
**Enterprise AI / RPA (quote-only)**
- Silna Health: pricing not public, custom quotes. Raised $27M. Launched "predictive document intelligence" for PA readiness in January 2026. — [Monetizely](https://www.getmonetizely.com/companies/silna); [HLTH, Jan 2026](https://hlth.com/insights/news/silna-launches-predictive-document-intelligence-to-improve-prior-authorization-readiness-2026-01-30); [Silicon UK](https://www.silicon.co.uk/press-release/silna-health-announces-27-million-in-funding-to-tackle-americas-prior-authorization-crisis)
- Infinitus: no published dollar rates. It combines a platform or license fee with per-task or per-minute usage (voice AI agents calling payers), with discounts for multi-year contracts and monthly minimums. — [Monetizely](https://www.getmonetizely.com/companies/infinitus); [FitGap](https://us.fitgap.com/products/040916/infinitus-ai-agents)
- Thoughtful AI: no public price. Positioned for "mid-market healthcare companies", with tiers banded by provider size ($100 to 250M band shown). Covers eligibility, claims and payment posting. — [Thoughtful plans](https://thoughtful.ai/plans); [G2](https://www.g2.com/products/thoughtful-automation-thoughtful/pricing); [Healthcare IT Today](https://www.healthcareittoday.com/2024/07/25/thoughtful-ai-launches-human-capable-ai-agents-raises-20m-in-new-funding/)
- An outsourced RCM benchmark: AdvancedMD charges 4 to 8% of collections. — [AdvancedMD](https://advancedmd.com/prices)
- Medallion (credentialing): pricing not public. A customer review describes a charge per provider profile plus a charge per payer per provider for enrollment. Medallion credentials under the network's delegated agreement instead of submitting a new application to each payer. — [G2](https://www.g2.com/products/medallion/pricing); [Elion review](https://elion.health/reviews/7ec5ba20-b29e-45f9-a2ea-34d9e4e85695)
- CoverMyMeds (McKesson) claims 1M+ providers, 350+ EHRs, and about 90% of industry ePA volume for pharmacy PA (its own claim). This makes drug PA a poor target. — [CoverMyMeds](https://covermymeds.health/our-solutions/prior-authorization)
- ePA adoption is about 53% (AHIP 2024). Surescripts reports 68k prescribers at 42 health systems ePA-enabled (May 2026). — [NAIC/PCMA presentation](https://content.naic.org/sites/default/files/call_materials/pcma-presentation.pdf)
- Multi-payer portals (NaviNet, Availity, athenaPayer) aim to consolidate portals, but practices still use many payer-specific ones (see MGMA above). — [NaviNet](https://nanthealth.com/payers/navinet/prior-authorizations/); [athenahealth](https://www.athenahealth.com/resources/blog/how-athenapayer-helps-scale-medical-epa)

**Browser-extension competitors (direct)**
- Magical: the Chrome extension is "100% free" and has about 750k users. Its newer agentic platform targets PA, referral intake, benefits verification, payment posting and denials. Agent pricing is not public. — [Magical for Healthcare](https://getmagical.com/roles/healthcare); [review](https://superfreshai.pages.dev/tools/magical-ai/)
- Timberas, "Prior Auth Autofill": claims coverage of Availity, Carelon, Evicore, Cohere, Optum and 60+ others. — [Chrome Web Store](https://chromewebstore.google.com/detail/timberas-prior-auth-autof/aeidpifogjdoninabfcbeklfegnodppf)
- MedAutoFill matches saved profile data to payer portals, PA forms, billing and credentialing sites. — [Chrome Web Store](https://chromewebstore.google.com/detail/cnpmpohneoaakpllhkaieoognepcalai)
- SamaCare CoPilot and "PriorAuth for providers" are also in the Chrome Web Store. — [SamaCare CoPilot](https://chromewebstore.google.com/detail/samacare-copilot/nfdckhhahobiljiefabaoggajfjckeei); [PriorAuth for providers](https://chromewebstore.google.com/detail/priorauth-for-providers/dcbfpdkfgkfojnpkbiflkhonamheemjn)
- Skyvern (browser-automation agents) markets PA automation on insurance portals. — [Skyvern](https://skyvern.com/blog/automate-healthcare-prior-authorization-insurance-portals)

**US insurance agencies**
- An Ivans survey: commercial-lines agents re-key data more than 70% of the time (62% overall) and cite slow portals and multiple logins. Survey year not confirmed. — [Risk & Insurance](https://riskandinsurance.com/re-keying-and-workflow-friction-are-costing-carriers-placement-ivans-survey-finds/)
- Big I 2022 study: only 7% used a commercial-lines rater, and 23% planned to. 41% cited multiple carrier interfaces as a challenge. (Older data.) — [Big I 2022 presentation](https://trustedchoice.independentagent.com/wp-content/uploads/2022/12/2022-Agency-Universe-Study-Presentation.pdf); [IIABL newsletter](https://issuu.com/iiabl/docs/2023_january_iiabl_newsletter_3_/s/18517608)
- 2026 Agency Universe: AI use went from 15% to 46% in two years. — [Insurance Business](https://www.insurancebusinessmag.com/us/news/technology/independent-agency-revenue-rose-at-three-in-four-firms-as-ai-adoption-tripled-big-i-study-finds-590958.aspx)
- Vendor claims: agents juggle 15 to 30+ portal logins and use 3 to 5 portals per commercial risk, and they submit to fewer carriers than eligible because portals are slow. — [QuoteSweep](https://www.quotesweep.com/blog/carrier-portal-bottleneck)
- Partial solutions: Semsee and Appulate do ACORD PDF upload or parsing, and Cytora/Applied do email-to-quote where carriers have straight-through-processing APIs. — [Semsee](https://semsee.com/press-releases/semsee-adds-acord-upload-and-download-to-its-small-commercial-insurance-platform); [Appulate](https://appulate.com/for-agents); [IIR on Cytora](https://iireporter.com/cytora-expands-applied-systems-relevance-to-carriers/)

### Inferences
- Gaps that remain for a browser filler:
  1. Commercial-lines and E&S carrier portals that comparative raters (EZLynx, PL Rating, Bold Penguin) do not cover, with ACORD 125/126/140 as the source document.
  2. Medical PA on payer-specific portals (not drug PA, which CoverMyMeds owns).
  3. Credentialing re-entry across CAQH, PECOS, Medicaid and payer forms for small groups and credentialing agencies.
  4. DME and home-health paperwork.
- Enterprise players sell outcomes (an agent does the whole PA) for six-figure contracts. A cheap human-in-the-loop filler is a different product for a different buyer: small practices, billing firms, and credentialing agencies with 2 to 50 seats.
- The free Magical extension anchors the price of plain autofill at $0. Paid value has to come from extracting data from source docs (referral PDFs, clinical notes, ACORD forms, provider CVs) and mapping it to each portal's fields.

### Gaps
- I did not retrieve prices for Cohere Health, Develop Health, AKASA, Notable, Verifiable, CredentialStream, Timberas or SamaCare. All appear to be quote-based or unlisted.
- No KLAS or G2 review data was gathered on extension accuracy.
- I did not check which carriers EZLynx, PL Rating and Bold Penguin cover.

---

## 4. Regulatory constraints and tailwinds (HIPAA/BAA, CMS-0057-F, DPDP, IRDAI)

### Takeaway
CMS-0057-F requires impacted payers (Medicare Advantage, Medicaid/CHIP, and federal-exchange QHPs) to have FHIR Prior Authorization APIs by January 1, 2027. Over 2027 to 2029 this will gradually shrink portal PA work for those lines, but commercial employer plans are not covered. A local-first design (no vendor servers touch PHI) is a real sales advantage and may avoid business-associate status. Any cloud LLM call with PHI needs a BAA chain.

### Cited Findings
- CMS-0057-F: payers must implement the Prior Authorization API starting January 1, 2027. Operational provisions began January 1, 2026: decision timeframes (72 hours expedited, 7 days standard), denial reasons, and public metrics. — [CMS fact sheet](https://www.cms.gov/newsroom/fact-sheets/cms-interoperability-and-prior-authorization-final-rule-cms-0057-f); [Federal Register](https://www.federalregister.gov/documents/2024/02/08/2024-00895/medicare-and-medicaid-programs-patient-protection-and-affordable-care-act-advancing-interoperability)
- Scope covers MA organizations, state Medicaid and CHIP (fee-for-service and managed care), and QHP issuers on the FFEs. Drugs are excluded from the PA API. — [CMS rule page](https://www.cms.gov/priorities/burden-reduction/overview/interoperability/policies-regulations/cms-interoperability-prior-authorization-final-rule-cms-0057-f)
- CMS blog, May 2026: payer ePA interfaces go live January 1, 2027, and CMS is proposing to extend ePA to drugs. — [CMS blog](https://www.cms.gov/newsroom/blog/moving-prior-authorization-21st-century)
- HHS: anyone who "creates, receives, maintains, or transmits" PHI on a covered entity's behalf is a business associate. The conduit exception is narrow and covers transmission only with transient access. — [HHS business associates](https://www.hhs.gov/hipaa/for-professionals/privacy/guidance/business-associates/); [HHS conduit FAQ](https://www.hhs.gov/hipaa/for-professionals/faq/can-a-csp-be-considered-to-be-a-conduit-like-the-postal-service-and-therefore-not-a-business-associate-that-must-comply-with-the-hipaa-rules/index.html); [HHS cloud guidance](https://www.hhs.gov/hipaa/for-professionals/special-topics/cloud-computing)
- An example of extension-vendor practice: Helperbird offers BAAs and has a signed BAA plus zero data retention with OpenAI. Text Blaze claims the conduit exception. (Vendor positions, not rulings.) — [Helperbird BAA](https://helperbird.com/baa/); [Text Blaze HIPAA](https://blaze.today/hipaa)
- India DPDP Rules were notified on 13 or 14 November 2025, with a phased roll-out. Data-fiduciary obligations (notice, consent, security, breach reporting) apply 18 months after publication, around 13 May 2027. — [PIB](https://pib.gov.in/PressReleasePage.aspx?PRID=2190655); [Bar & Bench](https://www.barandbench.com/view-point/meity-notifies-final-digital-personal-data-protection-rules-2025)
- IRDAI Master Circular (29 May 2024): insurers must decide cashless authorization within 1 hour and final discharge within 3 hours. Systems were due by 31 July 2024. — [ThePrint](https://theprint.in/economy/cashless-claims-within-an-hour-and-discharge-from-hospital-in-3-hours-says-irdais-master-circular/2107998); [Tribune](https://tribuneindia.com/news/irdai-sets-three-hour-limit-to-settle-cashless-health-claims-626490)
- The NHCX (National Health Claims Exchange) aims to put hospitals and insurers on one digital platform. — [Daily Pioneer](https://dailypioneer.com/news/pm-jay-facilitated-over-13-crore-hospital-admissions-says-nadda)
- PM-JAY pre-auth: mandatory for specified packages. Telephonic pre-auth is allowed in emergencies, with documents uploaded within 24 hours. TMS auto-approves if the pre-auth panel doctor does not act within 6 working hours. — [NHA process flow](https://sha.uk.gov.in/ScannedDocs/WebSite/Uploads/CLAIM_ADJ/pm-jay-process-flow-at-empanelled-hospitals-6-5-19.pdf)

### Inferences
- **CMS-0057-F is a 2 to 4 year headwind for PA portal filling in MA and Medicaid.** Once payer APIs exist, EHR vendors and ePA intermediaries (Availity, CoverMyMeds, athena) will route these PAs electronically. But provider-side EHR adoption of the FHIR PA workflows will lag, commercial plans are exempt, and portals stay in use for attachments and appeals. Expect the portal work to persist through at least 2028. The less-regulated categories are more durable: credentialing, commercial-payer PA, DME and home health, and insurance agency work.
- **Local-first as an advantage:** if extraction and mapping run on-device and no PHI or telemetry reaches vendor servers, the vendor arguably neither creates, receives, maintains nor transmits PHI. That makes a BAA possibly unnecessary and security review much simpler for small practices. Counsel should confirm this; there is no direct HHS guidance on purely local extensions. Practices will still ask for a BAA, so be ready to sign one anyway, since it is cheap insurance for sales.
- If the tool uses a cloud LLM to read clinical PDFs, it needs a BAA with the LLM provider (e.g., zero-retention enterprise APIs), and the vendor becomes a business associate.
- "Human submits" is a regulatory and liability strength. It avoids fully automated submissions to payer portals, which many portal terms of use restrict. Portal ToS should still be checked for bans on automation and extensions.
- India: in the 1-hour cashless window, speed of TPA-portal entry at hospital insurance desks matters. Under DPDP, a local-first tool keeps the vendor out of the data-processor role.

### Gaps
- I did not verify whether any payer portal (Availity, UHC, Cigna) explicitly bans browser autofill or automation extensions in its ToS.
- I found no data on NHCX adoption in 2026, on how many insurers and TPAs accept NHCX claims, or on whether private TPA portals are being replaced by it.

---

## 5. Willingness to pay and channels

### Takeaway
The anchors are $0 (free Magical extension), $15 to $63 cost per PA, $100 to $300 per credentialing application outsourced, and enterprise AI deals that are custom-priced. A small practice or billing firm will plausibly pay $30 to $100 per seat per month, or per-form fees for credentialing. The best channels are outsourced billing, RCM and credentialing firms (many seats, same workflows), then AAPC/MGMA communities. For insurance, Big I and state associations.

### Cited Findings
- Cost anchors: $15.80 per PA (JAMA Dermatology), $15 to $63 per drug PA, and $100 to $300 per payer per provider for outsourced credentialing. — [AJMC](https://ajmc.com/view/prescription-drug-prior-authorization-costs-to-pharmacies-and-physicians); [Medwave](https://medwave.io/category/medical-credentialing-cost/)
- 40% of physicians have staff dedicated to PA, which points to a clear buyer and user. — [AMA](https://www.ama-assn.org/press-center/ama-press-releases/ama-survey-prior-authorization-reform-pledge-falls-short-physicians)
- Big I offers members an ACORD license (December 2025), showing Big I as a distribution and partner channel for agency tools. — [ACORD news](https://acord.org/news-detail/2025/12/04/acord-license-available-for-big-i-members)
- 86% of agencies prefer servicing through the agency rather than sending customers to carrier self-service portals, so agency staff keep doing the portal work. — [Insurance Journal](https://www.insurancejournal.com/magazines/mag-editorsnote/2026/10/05/887591.htm)
- MGMA, AMA and AAPC publish PA burden research and run member communities (MGMA Stat polls, AAPC resources). — [MGMA](https://www.mgma.com/articles/the-prior-authorization-landscape-in-2025); [AAPC](https://www.aapc.com/resources/reducing-pre-authorization-burdens-for-patients-and-providers)
- In India, Arogya Mitras are certified frontline staff posted at every empanelled hospital and trained under NHA or state agencies. That is a concentrated but scheme-controlled channel. — [Policybazaar](https://www.policybazaar.com/health-insurance/govt-scheme/arogya-mitra/)

### Inferences
- Pricing models to test (**[assumptions]**): $39 to $79 per seat per month for PA and eligibility filling; $10 to $25 per completed credentialing application (well under the $100 to $300 outsourced rate); $29 to $49 per seat per month for agency CSRs; ₹299 to ₹799 per month in India.
- Channel ranking:
  1. Outsourced medical billing, RCM and credentialing companies, including offshore RCM firms in India and the Philippines that key into US portals. Their staff are pure form fillers, which matches the user's observation that there are people whose job is filling forms.
  2. Chrome Web Store SEO plus AAPC and r/medicalbilling community content.
  3. MGMA and HFMA conferences, which reach larger groups and are slower.
  4. Big I and state agent associations, plus AMS marketplaces (Applied, Vertafore).
  5. India: TPA-desk staff at private hospitals, and POSP platforms (PB Partners, InsuranceDekho), as B2B2C.
- Offshore RCM firms are a notable wedge. They are a very large employer of people who fill US payer portals, they are price-sensitive but buy per seat, and the founder is India-based.

### Gaps
- I found no published survey of practice WTP for PA automation software.
- I found no count of offshore RCM and billing staff in India keying into US portals.
- HFMA and AAPC sponsorship and marketplace costs were not researched.
