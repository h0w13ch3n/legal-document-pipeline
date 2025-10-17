"""
Generate sample legal document data for pipeline demonstration.

Creates realistic (but fictional) legal documents, case metadata, and email communications
to test the pipeline's ability to process unstructured legal content.
"""

import pandas as pd
import json
from pathlib import Path
import random
from datetime import datetime, timedelta

# Create data directory
DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)

print("="*70)
print("LEGAL DOCUMENT SAMPLE DATA GENERATOR")
print("="*70)

# Sample case types and statuses
CASE_TYPES = [
    'Criminal',
    'Civil',
    'Administrative',
    'Military Justice',
    'Contract Dispute'
]
STATUSES = [
    'Open',
    'Under Review',
    'Closed',
    'Pending',
    'Appeal'
]
LEGAL_TERMS = [
    'pursuant to',
    'hereby',
    'whereas',
    'therefore',
    'plaintiff',
    'defendant',
    'counsel',
    'court',
    'jurisdiction',
    'statute',
    'precedent',
    'motion',
    'discovery',
    'testimony',
    'evidence',
    'ruling',
    'judgment'
]

# ============================================================================
# 1. Generate Case Documents CSV
# ============================================================================
print("\n[1/3] Generating case documents CSV...")

cases = []
for i in range(1, 51):
    case_id = f"CASE-2024-{i:04d}"
    filing_date = datetime.now() - timedelta(days=random.randint(1, 365))
    
    # Generate realistic case description
    case_type = random.choice(CASE_TYPES)
    descriptions = {
        'Criminal': f"Prosecution of violations under UCMJ Article {random.randint(80, 134)}",
        'Civil': f"Civil action regarding {random.choice(['contract breach', 'property dispute', 'tort claim'])}",
        'Administrative': f"Administrative action for {random.choice(['discharge proceedings', 'security clearance', 'misconduct'])}",
        'Military Justice': f"Court-martial proceedings for {random.choice(['absence without leave', 'disobedience', 'dereliction of duty'])}",
        'Contract Dispute': f"Contract dispute regarding {random.choice(['procurement', 'services', 'equipment delivery'])}"
    }
    
    cases.append({
        'case_id': case_id,
        'case_type': case_type,
        'status': random.choice(STATUSES),
        'filing_date': filing_date.strftime('%Y-%m-%d'),
        'assigned_attorney': f"MAJ {random.choice(['Smith', 'Johnson', 'Williams', 'Brown', 'Jones'])}",
        'description': descriptions[case_type],
        'priority': random.choice(['High', 'Medium', 'Low']),
        'last_updated': (filing_date + timedelta(days=random.randint(1, 30))).strftime('%Y-%m-%d')
    })

df_cases = pd.DataFrame(cases)
df_cases.to_csv(DATA_DIR / 'case_documents.csv', index=False)
print(f"   ✓ Created case_documents.csv with {len(df_cases)} case records")

# ============================================================================
# 2. Generate Email Communications JSON
# ============================================================================
print("\n[2/3] Generating email communications JSON...")

emails = []
sender_names = ['CPT America', 'MAJ Hulk', 'LTC Widow', 'COL Deadpool', 'CW3 Hawkeye']
legal_assistants = ['Ms. Martinez', 'Mr. Wilson', 'Ms. Taylor', 'Mr. Jackson']

for i in range(1, 76):
    # Randomly reference existing cases
    case_ref = random.choice(cases)['case_id'] if random.random() > 0.3 else None
    
    email_timestamp = datetime.now() - timedelta(hours=random.randint(1, 2000))
    
    # Generate realistic legal email content
    subjects = [
        f"RE: {case_ref} - Motion for Discovery",
        f"FW: Client Interview Notes - {case_ref}",
        f"Update on {case_ref}",
        "Weekly Case Review Meeting",
        f"{case_ref} - Evidence Collection Status",
        "Legal Research: Precedent Cases",
        f"Deposition Scheduled for {case_ref}",
        "Team Meeting Notes"
    ]
    
    # Create email body with legal terminology
    body_templates = [
        f"Pursuant to our discussion, I have reviewed the materials for {case_ref}. "
        f"The evidence suggests {random.choice(['compelling grounds for', 'insufficient basis for', 'potential issues with'])} "
        f"our current position. {random.choice(LEGAL_TERMS).capitalize()} the regulations, "
        f"we should consider {random.choice(['filing a motion', 'requesting an extension', 'scheduling depositions', 'conducting additional discovery'])}.",
        
        f"Hereby notifying all counsel that {case_ref} has been scheduled for "
        f"{random.choice(['preliminary hearing', 'status conference', 'motion hearing'])} "
        f"on {(email_timestamp + timedelta(days=random.randint(7, 30))).strftime('%Y-%m-%d')}. "
        f"Please review all relevant materials and prepare accordingly.",
        
        f"Following up on {case_ref}. The {random.choice(['plaintiff', 'defendant', 'respondent'])} "
        f"has submitted additional documentation. Our team is reviewing for potential "
        f"{random.choice(['admissibility issues', 'relevance concerns', 'procedural objections'])}. "
        f"Will update after consultation with {random.choice(sender_names)}.",
        
        f"Weekly update: Currently handling {random.randint(3, 8)} active cases. "
        f"Priority items include {case_ref} discovery deadline and upcoming court appearances. "
        f"Need to coordinate with {random.choice(legal_assistants)} on documentation."
    ]
    
    if emails:
        emails.append({
            'id': f"EMAIL-{i:05d}",
            'from': random.choice(sender_names + legal_assistants),
            # 'to': random.choice([name for name in sender_names if name != emails[-1]['from'] if emails else sender_names]),
            'to': random.choice([name for name in sender_names if name != emails[-1]['from']]),
            'subject': random.choice(subjects),
            'body': random.choice(body_templates),
            'timestamp': email_timestamp.isoformat(),
            'case_reference': case_ref,
            'has_attachments': random.choice([True, False])
        })
    else:
        emails.append({
            'id': f"EMAIL-{i:05d}",
            'from': random.choice(sender_names + legal_assistants),
            'to': random.choice([name for name in sender_names]),
            'subject': random.choice(subjects),
            'body': random.choice(body_templates),
            'timestamp': email_timestamp.isoformat(),
            'case_reference': case_ref,
            'has_attachments': random.choice([True, False])
        })

with open(DATA_DIR / 'email_communications.json', 'w') as f:
    json.dump(emails, f, indent=2)
print(f"   ✓ Created email_communications.json with {len(emails)} email records")

# ============================================================================
# 3. Generate Legal Brief Text Document
# ============================================================================
print("\n[3/3] Generating legal brief sample text...")

# Create a realistic legal brief excerpt
legal_brief = f"""DEPARTMENT OF THE ARMY
OFFICE OF THE JUDGE ADVOCATE GENERAL
LEGAL BRIEF

CASE NO: {cases[0]['case_id']}
DATE: {datetime.now().strftime('%d %B %Y')}

RE: Motion for Summary Judgment

I. STATEMENT OF FACTS

Pursuant to Article 32, UCMJ, and in accordance with Military Rule of Evidence 103, 
this brief addresses the motion for summary judgment filed on behalf of the respondent.

The facts of this case are as follows: On or about {(datetime.now() - timedelta(days=180)).strftime('%d %B %Y')}, 
the respondent was alleged to have violated Article 92, UCMJ (Failure to Obey Order or Regulation). 
The government's evidence, submitted during the discovery phase, includes witness testimony, 
documentary evidence, and physical evidence collected at the scene.

II. LEGAL ARGUMENT

A. Standard for Summary Judgment

Under Rule 56 of the Federal Rules of Civil Procedure, summary judgment is appropriate when 
there is no genuine dispute as to any material fact and the movant is entitled to judgment 
as a matter of law. The burden rests with the moving party to demonstrate the absence of 
genuine issues of material fact.

B. Application to Present Case

The evidence presented by the government fails to establish a prima facie case. Specifically:

1. The testimony of the key witness, SGT Thompson, is uncorroborated and contradicts 
   physical evidence documented in Exhibit A.

2. The alleged order was not properly promulgated in accordance with AR 600-20, thereby 
   raising questions regarding its enforceability.

3. Precedent established in United States v. Johnson, 48 M.J. 662 (1998), supports the 
   position that ambiguous orders cannot form the basis for criminal liability.

III. CONCLUSION

For the foregoing reasons, and pursuant to the applicable rules and regulations, the defense 
respectfully requests that this court grant the motion for summary judgment and dismiss all 
charges against the respondent.

Respectfully submitted,

MAJ Sarah K. Williams
Trial Defense Counsel
U.S. Army Legal Services Agency

---

CERTIFICATE OF SERVICE

I hereby certify that a copy of the foregoing brief was served upon opposing counsel via 
electronic mail on {datetime.now().strftime('%d %B %Y')}.

---

EXHIBIT LIST

Exhibit A: Witness Statement - SGT Michael Thompson
Exhibit B: Physical Evidence Log
Exhibit C: Regulatory Guidance (AR 600-20 excerpts)
Exhibit D: Case Law Citations

---

PROCEDURAL HISTORY

{(datetime.now() - timedelta(days=150)).strftime('%d %B %Y')}: Initial charges filed
{(datetime.now() - timedelta(days=120)).strftime('%d %B %Y')}: Article 32 hearing completed
{(datetime.now() - timedelta(days=90)).strftime('%d %B %Y')}: Discovery period commenced
{(datetime.now() - timedelta(days=30)).strftime('%d %B %Y')}: Motion for summary judgment filed
{datetime.now().strftime('%d %B %Y')}: Brief submitted

---

SUPPORTING DOCUMENTATION

The defense has reviewed all materials provided during discovery, including but not limited to:
- Personnel records of the respondent
- Training records demonstrating completion of required courses
- Email correspondence between command staff
- Previous performance evaluations
- Witness interview transcripts

Each piece of evidence has been catalogued and indexed for court review. The defense maintains 
that a thorough examination of these materials supports the conclusion that the government 
cannot meet its burden of proof beyond a reasonable doubt.

IV. ADDITIONAL CONSIDERATIONS

The court should also consider the respondent's exemplary service record, which includes multiple 
commendations and a demonstrated history of compliance with military regulations. Character 
witnesses are prepared to testify to the respondent's reputation for truthfulness and adherence 
to duty.

Furthermore, the circumstances surrounding the alleged offense include mitigating factors that 
warrant consideration in the interests of justice and military good order and discipline.

WHEREFORE, the defense respectfully prays that the court grant this motion and provide such 
other relief as the court deems just and proper.
"""

with open(DATA_DIR / 'legal_brief_sample.txt', 'w') as f:
    f.write(legal_brief)
print(f"   ✓ Created legal_brief_sample.txt ({len(legal_brief)} characters)")

# ============================================================================
# Summary
# ============================================================================
print("\n" + "="*70)
print("DATA GENERATION COMPLETE")
print("="*70)
print(f"\nGenerated files in '{DATA_DIR}' directory:")
print(f"  • case_documents.csv          ({len(df_cases)} records)")
print(f"  • email_communications.json   ({len(emails)} records)")
print(f"  • legal_brief_sample.txt      ({len(legal_brief.split())} words)")
print("\nYou can now run the pipeline with: python pipeline.py")
print("="*70)
