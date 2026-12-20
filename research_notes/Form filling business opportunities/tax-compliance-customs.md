# Form-filling assistant for tax, compliance and customs professionals (India + US)

Scope: a browser extension that fills web forms and government portals from a reviewed client data store. A human always submits. Buyers are professionals who file for many clients.

Method note: research was done 21 Dec 2026 through web search (about 18 queries). Most figures come from search-result summaries of the cited pages, not from full page reads. Verify the exact numbers against the primary page before putting them in a pitch. Undated or older data is flagged inline.

## 1. How many practitioners are there, and how much client volume do they handle?

### Takeaway
India's core buyer pool is about 1.6 lakh CAs holding a Certificate of Practice. They serve about 1.67 crore active GST taxpayers and about 8.8 crore ITR filers a year. The US pool is about 880k PTIN holders, including about 209k CPAs and about 65k EAs. US customs is small, at about 13k licensed brokers.

### Cited Findings
**India**
- ICAI total membership was 4,23,105 as of 1 Apr 2025 (19,488 new members in FY25): 1,19,394 FCAs and 3,03,710 ACAs. — [JurisHour](https://www.jurishour.in/columns/india-has-around-4-23-lakh-active-ca/); [Careers360](https://finance.careers360.com/articles/icai-student-and-member-report-2025)
- As of 28 Feb 2025: 4,07,629 members, of whom **1,59,557 hold a Certificate of Practice**. About 38% are in full-time or part-time practice. — [taxconcept.net ICAI stats](https://taxconcept.net/icai/statistics-of-icai-members-students-firms-till-28th-february-2025/)
- GST active taxpayers were **1,67,14,646 as of 30 Jun 2026** (1,48,70,332 normal and 13,55,180 composition), up from 1,53,56,323 in June 2025. Cumulative returns reached 192.27 crore, and the peak day saw 43.51 lakh returns filed. — [GSTN 9 Years report](https://tutorial.gst.gov.in/offlineutilities/gst_statistics/9YearsReport.pdf); [JurisHour 8 years](https://www.jurishour.in/gst/8-years-gst-india-annual-collections-taxpayers/)
- GSTR-3B on-time compliance is reported at anywhere from 75–80% to 95% depending on source and definition. The sources conflict. — [CAclubindia](https://www.caclubindia.com/news/gst-marks-8-years-of-transformative-journey-25607.asp); [Outlook Business](https://www.outlookbusiness.com/news/number-of-gst-return-filers-up-65-to-113-crore-in-5-years-90-filing-tax-payment-form-in-time)
- About **8.80 crore ITRs were filed for AY 2025-26** (Parliament data), and 24.64 lakh were still pending processing. AY 2026-27 filings passed 5.9 crore by early Aug 2026. — [Free Press Journal](https://www.freepressjournal.in/business/880-crore-itrs-filed-but-2464-lakh-still-pending-refund-wait-raises-big-questions); [NewsKarnataka](https://newskarnataka.com/finance/itr-filings-cross-5-9-crore-no-deadline-extension-yet/02082026/)

**US**
- **879,698 current 2026 PTINs** as of 1 Aug 2026, with 2,310,968 issued since 2010. 870,679 held 2025 PTINs as of 1 Dec 2025. — [IRS Return Preparer statistics](https://irs.gov/tax-professionals/return-preparer-office-federal-tax-return-preparer-statistics)
- Credential breakdown: **208,519 CPAs**, 26,039 attorneys and **about 64,522 EAs** (Dec 2025; another IRS snapshot shows 65,103). The rest are unenrolled preparers. — [IRS](https://irs.gov/tax-professionals/return-preparer-office-federal-tax-return-preparer-statistics)
- The number of US EAs grew about 6% since fall 2024 (NAEA, Mar 2026). NAEA membership is claimed at about 11,000, but that figure is undated and unreliable. — [EA Journal](https://eajournal.naea.org/2026/03/growing-the-profession/); [Wikipedia](https://en.wikipedia.org/wiki/National_Association_of_Enrolled_Agents)
- TIGTA found more than 38,000 preparers using noncompliant PTINs who prepared over 2.2M returns in 2025. — [TaxProf blog](https://taxprofblog.aals.org/2026/10/24/tigta-2-2-million-tax-returns-prepared-using-noncompliant-ptins/) (secondary source)

**Customs**
- US: CBP references about **13,000 individually licensed brokers**. An undated CBP page says about 14,454 "active licensed customs brokers", which likely includes entities. FreightWaves says about 11,000 (undated). — [CBP becoming a broker](https://cbp.gov/trade/programs-administration/customs-brokers/becoming-customs-broker); [CBP announcement](https://www.cbp.gov/newsroom/announcements/senior-official-performing-duties-commissioner-troy-miller-addresses); [FreightWaves](https://www.freightwaves.com/?p=327465)
- India: Customs brokers are licensed under CBLR 2018 and managed on the CBLMS portal. A May 2024 Chennai Customs notice mentions more than 34,500 applications filed on it. That counts applications, not licensees. — [Bangalore Customs PN](https://bangalorecustoms.gov.in/wp-content/uploads/2024/05/city_pn_22_2022.pdf); [vatupdate](https://www.vatupdate.com/?p=104680)

### Inferences
- If every GST registrant were served by a practising CA, each CoP holder would carry about 100 GSTINs (1.67 cr ÷ 1.6 lakh). In practice many registrants are served by non-CA tax practitioners and accountants, or file themselves. A typical small CA practice plausibly handles tens to a few hundred GST clients, plus several hundred ITRs.
- The US market is roughly 5x India's by headcount, but most US federal work is already e-filed through software. The addressable wedge in the US is narrower (see section 3).

### Gaps
- Number of CA firms or practice units (ICAI publishes it, but I didn't retrieve it), ICSI member and CS-in-practice counts, number of GST Practitioners enrolled on GSTN, and the article assistant headcount (likely over 1 lakh, but I found no source).
- India licensed customs broker headcount: I found no Rajya Sabha or CBIC figure.
- No survey data on clients per practitioner in either country.

## 2. Which India portals are still manual web-form entry, what are the pain points and penalties, and how well do current tools cover them?

### Takeaway
MCA21 V3 moved company filings from offline PDF upload to online web forms and has been glitchy through 2025. This is the strongest India wedge. GST returns are largely covered by GSP/ASP software via API or JSON. Registrations and amendments, notice replies, and many smaller portals stay manual. Practitioners report repeated multi-client logins as a top time sink. CAPTCHA and OTP are mandatory at login and must stay with the human.

### Cited Findings
- **MCA V3 is web-form based:** "Compared with V2, version 3 permits users to fill out forms online rather than filling them offline and uploading them." V3 has 38 new e-forms; sources conflict on the 2023 vs 2025 launch phases. — [Business Standard](https://www.business-standard.com/economy/news/mca-version-3-portal-improves-user-experience-post-glitches-125071600875_1.html); [StudyCafe](https://studycafe.in/mca-version-3-portal-faces-glitches-despite-annual-returns-filing-deadline-extension-to-december-2025-396980.html)
- ICSI letters dated Sep and Dec 2025 report AOC-4 validation errors, SRNs not generated or retrievable after submission, DIR-3 KYC OTP failures, and **incorrect prefilled data**. ICSI sought a late-fee waiver. — [ICSI 20.12.2025](https://www.icsi.edu/media/webmodules/DCL/Functioning_of_MCA21_V3_Portal_Issues_and_Challenges_faced_by_stakeholders_20.12.2025.pdf); [ICSI 29.09.2025](https://www.icsi.edu/media/webmodules/Functioning_of_MCA_21_V3_Portal_and_Annual_Filing_Extension_29.09.2025.pdf); [TaxGuru](https://taxguru.in/company-law/icsi-flags-mca-21-v3-portal-glitches-seeks-late-fee-waiver.html)
- Professionals said the extension of the annual filing deadline to 31 Dec 2025 "is not enough". MCA asked LTIMindtree to boost server capacity. — [Business Standard Oct 2025](https://www.business-standard.com/finance/news/mca-portal-technical-glitches-deadline-extension-not-enough-125102100534_1.html); [Taxscan](https://www.taxscan.in/top-stories/mca-works-to-fix-technical-glitches-on-version-3-portal-lti-mindtree-asked-to-review-server-capacity-and-user-issues-1435835)
- **GST login:** CAPTCHA is required at every login, and OTP goes to the registered mobile or email. Multi-factor authentication covers tax practitioners. Repeated failed logins cause roughly 30-minute lockouts. One secondary source reports a 2-hour cooldown on repeated OTP requests. — [GST tutorial FAQ](https://tutorial.gst.gov.in/userguide/registration/FAQs_Logging_Managing_Username_Password.htm); [Tally MFA guide](https://tallysolutions.com/gst/mfa-on-the-gst-portal/); [Suvit](https://www.suvit.io/post/fixes-for-gst-portal-login-issues)
- **Existing multi-client login helpers** (Chrome extensions and Excel tools) autofill GSTIN credentials for many clients, but CAPTCHA mostly stays manual. Some claim to auto-solve reCAPTCHA. The category exists and is cheap. — [GST Login Autofill (Chrome store)](https://chromewebstore.google.com/detail/gst-login-autofill/lckpkhdlkdolmffaokfdngemafnelkbe?hl=en); [DueTax](https://chromewebstore.google.com/detail/duetax-gst-login-info-man/hjbbgdocnhfkcoadhkogohjmhocfmcph); [GST multi portal login tool](https://excel-utilities1.odoo.com/gst-multi-portal-login-tool)
- ICAI's own AI use-case gallery lists GST portal bots and a "Tax Pro Vault" credential manager, which suggests demand from within the profession. — [ICAI AI use case 188](https://ai.icai.org/usecases_details.php?id=188); [id 176](https://ai.icai.org/usecases_details.php?id=176)
- **Pain evidence (CAclubindia, 2025–26 threads):** practitioners list repeated portal logins to check notices and filing status, data cleanup, and chasing clients as their biggest monthly time losses. GSTR-2B reconciliation and PDF cleanup are top "wish I could automate" tasks. — [CAclubindia: where does your practice lose time](https://www.caclubindia.com/forum/ca-practitioners-where-does-your-practice-actually-lose-the-most-time-every-month--615049.asp); [One task to automate](https://www.caclubindia.com/forum/one-task-you-wish-you-could-automate-today--614824.asp); [Bottlenecks after Tally/ClearTax](https://www.caclubindia.com/forum/real-operational-bottlenecks-after-firms-use-tally-cleartax-gst-portal-or-other-filing-tool-615606.asp)
- Vendor claims that firms spend 60–80% of their time on repetitive tasks are unsupported marketing. — [Vyapar TaxOne](https://taxone.vyapar.com/post/lessons-from-implementing-automation-in-ca-firms)
- **Penalties:** GSTR-3B late fees are Rs 50/day (Rs 20/day for nil returns, capped at Rs 500). Sources conflict on the cap for regular returns (Rs 5,000, Rs 10,000, or turnover slabs). ITR Sec 234F late fees are Rs 1,000–5,000. Sec 234E TDS/TCS late fees are Rs 200/day. — [ClearTax late fees](https://cleartax.in/s/gst-return-late-fees?forcecachereload=1); [TaxAJ](https://www.taxaj.com/learn/gst-late-fee-for-gstr-3b-and-gstr-1/); [Bajaj Finserv](https://www.bajajfinserv.in/penalty-for-late-filing-of-itr)
- **ICEGATE e-Sanchit** is document upload only: PDFs of 1 MB or less, up to 5 at a time, signed with a DSC, returning an IRN. It is an upload flow rather than field entry, and data-heavy BE/SB filing goes through RES/EDI-type utilities. — [Jawahar Customs e-Sanchit procedure](https://jawaharcustoms.gov.in/pdf/PN-2017/eSANCHIT_Step_by_Step_Procedure_updated.pdf); [Masters India](https://www.mastersindia.co/blog/esanchit/)

**Existing India tools and prices** (mostly third-party listings, so treat them as indicative)
- Winman GST lists at ₹9,470 one-time (₹4,740 discounted), and Winman CA-ERP at ₹14,830 one-time. — [Techjockey](https://www.techjockey.com/detail/winman-gst-software); [Freedom251](https://freedom251.com/apps/winman/)
- Saral GST is listed at ₹4,199–6,900, and Gen GST at about ₹5,000 per unit. — [IndiaMART](https://m.indiamart.com/impcat/gst-software.html); [Techjockey GST category](https://www.techjockey.com/category/gst-software/windows)
- The ClearTax CA "Expert Pack" covers up to 300 GSTINs with 3,000 invoices per GSTIN per year and 5 users. An unlimited-GSTIN renewal is shown at about $1,000/yr (USD display, undated). — [ClearTax Expert Pack 300](https://cleartax.in/services/gst_for_ca_and_experts_pack_300GSTIN/p); [Unlimited renewal](https://cleartax.in/services/gst_for_ca_and_experts_pack_unlimitedGSTIN_renewal/p)
- No price was found for Computax, Taxmann or Zoho Books in this pass.

### Inferences
- Manual web-form entry still dominates for the following (based on the portal mechanics above plus domain knowledge; verify each one):
  - MCA V3 forms (AOC-4, MGT-7, DIR-3 KYC, INC-series, LLP forms), confirmed.
  - GST REG-01 and amendments, LUTs, refund applications (RFD-01) and notice replies.
  - Income-tax portal online forms (Form 10-series, 15CA, rectification and grievance responses).
  - EPFO/ESIC employer registrations and employee onboarding.
  - Shram Suvidha, state PT/shop-establishment portals, Udyam registration, and DGFT IEC updates.
- Bulk returns such as GSTR-1/3B, ITR, TDS and BE/SB are mostly handled by GSP software or offline utilities through API or JSON. A browser form-filler would compete poorly there.
- The best India wedge is MCA V3 plus GST registration and notices, then the long tail of state and labour portals. Desktop GST tools don't cover these, and incorrect prefill (ICSI) is a pain the reviewed client data store directly addresses.
- Price anchors: India practitioners pay about ₹4k–15k per product, often one-time plus AMC. A form-filler will likely need to price at ₹3k–12k per seat per year to fit, or about ₹1k/month for a firm.
- The extension must stop at CAPTCHA and OTP and hand control to the human. Auto-solving them invites lockouts and breaches of the portals' security controls. Positioning should be "fills fields, you log in and submit".

### Gaps
- No official time-per-form data (for example, minutes per AOC-4 or per GST REG amendment).
- Portal terms of use regarding browser automation were not retrieved for GST, ITD or MCA.
- No confirmed INR prices for ClearTax CA packs, Computax or Taxmann.

## 3. Which US filings are still manual web forms, what is the pain, and what do existing tools cost?

### Takeaway
The clearest US manual-portal work is multistate sales and use tax returns (46 states, each with its own portal and format) and Secretary of State annual reports. Incumbents charge per state per year (about $199–$800 or more), which gives a strong price umbrella for a cheaper fill-assist tool used by the firm's own staff.

### Cited Findings
- Sales tax is filed separately in 46 states with different formats. TaxJar estimates about **45 minutes per state for simple filings and about 1.5 hours averaged**, or about **69 hours per month for a 46-state filer**. These are vendor-sourced figures. — [TaxJar blog](https://www.taxjar.com/blog/unlocking-efficiency-the-time-saving-benefits-of-sales-tax-automation)
- An accounting firm case study describes its previous process as "filing individually for clients, often through various state websites that were tedious and time-consuming". A Texas return took up to 3 hours to prepare manually (vendor case study). — [Avalara customer story (PMBA)](https://www.avalara.com/us/en/about/customer-stories/pmba.html); [CPA Practice Advisor](https://www.cpapracticeadvisor.com/2022/04/22/building-a-next-gen-sales-tax-practice/49209/)
- **TaxJar AutoFile** is about $50–55 per return on top of a subscription starting around $39/month. Starter includes 2 AutoFile credits per year. — [TaxJar support](https://support.taxjar.com/article/409-how-much-does-autofile-cost); [Zamp](https://zamp.com/article/taxjar-pricing)
- **Avalara** charges per state per entity: Core Compliance at about $79/state/month or about $699–799/state/year, with a 3-state minimum. Managed Returns overage is $80+ per return. The figures come mostly from competitor blogs and conflict with each other. — [Avalara pricing](https://www.avalara.com/us/en/simplify/pricing.html); [Zamp Avalara pricing](https://zamp.com/blog/avalara-pricing); [Kintsugi](https://trykintsugi.com/blog/avalara-alternatives)
- **Harbor Compliance** annual report service costs **$199 per state** plus state fees, with up to 40% volume discounts. Its registered agent service is $99 in the first year, renewing at $149–199. Third-party reviews quote $100–175 per state. — [Harbor annual reports](https://harborcompliance.com/annual-report); [Harbor registered agent](https://harborcompliance.com/registered-agent); [LLC University review](https://www.llcuniversity.com/harbor-compliance-review/)

### Inferences
- **Bottom-up US estimate (assumptions, not sourced):** suppose 20–30% of the about 270k CPAs plus EAs (roughly 55k–80k professionals) regularly do state portal work. That work includes sales tax for small e-commerce clients that are not on Avalara, SoS annual reports, payroll and SUI registrations, and business licence renewals. At $30–60 per seat per month, the SAM is about **$20–58M ARR**. Unenrolled preparers (about 580k) are mostly seasonal 1040 preparers with little portal work, so they are low value.
- Value proof: one 20-state client at about 45 minutes per return comes to about 15 staff hours a month. Cutting that by half is worth hundreds of dollars a month at billable rates.
- Positioning vs incumbents: Avalara and TaxJar are aimed at the merchant, are priced per state or return, and file on the merchant's behalf. A firm-side assistant that fills any state portal from the firm's reviewed data is a complement. It also undercuts them for low-volume clients.

### Gaps
- No independent (non-vendor) Reddit or forum evidence was retrieved for r/Accounting or r/tax on state portal pain.
- CT Corporation and Middesk pricing were not retrieved. Middesk does business verification and registrations; CT pricing is quote-based.
- No counts of state SUI and withholding registrations, or of 1099/W-9 vendor-portal workload.
- Login and terms constraints on state portals (MFA, CAPTCHA, ID.me) were not researched.

## 4. Which customs and freight filings are manual web forms, and what channels reach these buyers?

### Takeaway
US core customs filings (entries and ISF) go through ABI/ACE EDI. Web forms are niche: FDA PNSI for prior notice when ABI isn't used, is down, or for mail shipments. In India, e-Sanchit is document upload. The real manual re-keying pain is freight forwarders entering the same shipment into many carrier booking portals, but I found no quantified study of it. Customs is a secondary segment.

### Cited Findings
- FDA prior notice can be filed via ABI/ACE or the **FDA Prior Notice System Interface (PNSI) web entry**. PNSI is required when ABI is unavailable and for international-mail and other transaction types ABI can't handle. PNSI v16.0.0 was released 21 Aug 2025. — [FDA filing prior notice](https://www.fda.gov/industry/prior-notice-imported-foods/filing-prior-notice-imported-foods); [PNSI web entry instructions](https://www.fda.gov/food/importing-food-products-united-states/prior-notice-system-interface-pnsi-step-step-instructions-completing-web-entry); [FDA ACS/ABI downtime](https://www.fda.gov/food/importing-food-products-united-states/submission-prior-notice-fda-articles-imported-food-during-periods-when-acsabi-not-operational)
- Lower-volume carriers rely on web portals for booking and confirmations, while larger ones use API or EDI. Staff fill the integration gaps by entering data into several systems and carrier-specific portals. — [SAP carrier integration blog](https://www.sap.com/africa/blogs/what-shippers-need-to-know-about-carrier-integration)
- "No carrier standard; each carrier needs custom integration" (industry exec). IATA ONE Record is reported at 100+ stakeholders, and forwarders still scraping portals get milestones later (vendor claim). — [Logistics Management](https://www.logisticsmgmt.com/article/2024_state_of_freight_forwarders_whats_next_is_happening_now/Technology); [GoFreight](https://gofreight.com/blog/air-cargo-digitalization)
- In an Adelante SCM 2024 survey of 71 forwarders and 3PLs, 84% cited productivity as the top reason to digitize. The survey did not measure re-keying. — [iTECHguides](https://www.itechguides.com/customer-demands-for-new-tech-are-a-dilemma-for-sme-freight-forwarders/)

**Channels (cited where found)**
- India: ICAI runs member services and branches, and its AI use-case portal showcases practitioner-built automation, which is a possible showcase and partnership channel. CAclubindia forums are active venues for practitioner pain threads. ICSI publicly lobbies on MCA V3 issues, so CS firms are a reachable, aggrieved segment. — [ICAI AI use cases](https://ai.icai.org/usecases_details.php?id=188); [CAclubindia forum](https://www.caclubindia.com/forum/ca-practitioners-where-does-your-practice-actually-lose-the-most-time-every-month--615049.asp); [ICSI MCA letter](https://www.icsi.edu/media/webmodules/DCL/Functioning_of_MCA21_V3_Portal_Issues_and_Challenges_faced_by_stakeholders_20.12.2025.pdf)
- US: NAEA (EAs) and the Avalara/TaxJar accountant partner programs show that firms already resell compliance to clients. — [Avalara managed returns for accountants](https://www.avalara.com/in/en-in/products/industry-solutions/managed-returns-for-accountants.html); [CPA Practice Advisor](https://www.cpapracticeadvisor.com/2022/10/03/automating-sales-tax/71476/)
- The Chrome Web Store already lists multi-client GST login helpers, which shows extension-store discovery works for this audience. — [GST Login Autofill](https://chromewebstore.google.com/detail/gst-login-autofill/lckpkhdlkdolmffaokfdngemafnelkbe?hl=en)

### Inferences
- **Bottom-up India estimate (assumptions):** 1.6 lakh CoP holders, of whom 50% have portal-heavy practices, each with 1–3 staff seats, gives about 80k firms and 1.6 lakh seats. At ₹6k per seat per year that is about **₹96–190 crore ARR (about $11–22M)**. CS firms, GST practitioners and non-CA tax consultants would add to this but are unquantified.
- **US customs:** About 13k brokers, but ABI covers their core filings, so web-form TAM is small, likely under $5M. Freight-forwarder carrier-portal re-keying may be larger but is unquantified. Treat it as a later expansion that needs a separate study.
- **Combined realistic serviceable market:** about $30–80M ARR across India and the US for practitioners. India gives volume and price sensitivity. The US gives higher ARPU, and the state-portal wedge is cleaner.

### Gaps
- No source confirmed whether ISF is filed through web interfaces by small filers.
- DGFT and ICEGATE web-form share is unknown.
- NCBFAA membership and the count of India freight forwarders and customs brokers were not found.
- Channel facts not sourced: CA WhatsApp group reach, NATP membership size, ICAI branch event costs.
- No willingness-to-pay survey for a form-filler specifically. Interviews are needed.
