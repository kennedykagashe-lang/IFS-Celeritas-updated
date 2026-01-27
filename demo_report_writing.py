# demo_report_writing.py - Demonstration of Report Writing Module
"""
Interactive demonstration of the AI-powered Report Writing module.
Shows real-world usage scenarios and AI assistant capabilities.
"""

from report_writing import (
    process_report_query,
    REPORT_TEMPLATES,
    DISCLOSURE_TEMPLATES,
    REPORT_KNOWLEDGE_BASE
)
from datetime import date

print("=" * 80)
print("IFS CELERITAS - REPORT WRITING MODULE DEMONSTRATION")
print("=" * 80)

# =============================================================================
# SCENARIO 1: New Auditor Learning How to Write Audit Report
# =============================================================================
print("\n" + "=" * 80)
print("SCENARIO 1: New Auditor Needs Guidance")
print("=" * 80)

print("\n👤 Junior Auditor: 'I've never written an audit report before. Can you help?'\n")

response = process_report_query("How do I write an audit report? What's the structure?")

print("🤖 AI Assistant Response:")
print(response["response"])

if response["suggestions"]:
    print("\n💡 Suggested Follow-up Questions:")
    for i, suggestion in enumerate(response["suggestions"][:4], 1):
        print(f"   {i}. {suggestion}")

if response["references"]:
    print("\n📚 Relevant Standards:")
    for ref in response["references"]:
        print(f"   • {ref['standard']}: {ref['title']}")

# =============================================================================
# SCENARIO 2: Going Concern Issue Identified
# =============================================================================
print("\n\n" + "=" * 80)
print("SCENARIO 2: Client Has Going Concern Issues")
print("=" * 80)

print("\n👤 Senior Auditor: 'The client has significant going concern uncertainties. What should I include in my report and disclosures?'\n")

response = process_report_query("client has going concern issues, what should I include in report and disclosure notes?")

print("🤖 AI Assistant Response:")
print(response["response"])

print("\n📝 Going Concern Disclosure Template:")
going_concern_template = DISCLOSURE_TEMPLATES["GOING_CONCERN"]
print(f"\nTitle: {going_concern_template['title']}")
print(f"Critical: {'⚠️  YES' if going_concern_template.get('critical') else 'No'}")
print(f"\nTemplate Excerpt:")
print(going_concern_template["template"][:400] + "...")

# =============================================================================
# SCENARIO 3: Preparing Disclosure Notes During Audit
# =============================================================================
print("\n\n" + "=" * 80)
print("SCENARIO 3: Preparing Disclosure Notes During Fieldwork")
print("=" * 80)

print("\n👤 Manager: 'I want to prepare disclosure notes as we complete each audit area to save time later. What templates are available?'\n")

print("🤖 AI Assistant: Available Disclosure Templates:")
print(f"\nTotal Categories: {len(DISCLOSURE_TEMPLATES)}")

for category, template in DISCLOSURE_TEMPLATES.items():
    title = template.get("title", category)
    references = template.get("references", [])
    refs_str = f" [{', '.join(references)}]" if references else ""
    print(f"   ✓ {title}{refs_str}")

print("\n💡 Best Practice: Save each disclosure note immediately after completing audit area")
print("   API Endpoint: POST /api/v1/reports/save-disclosure")

# =============================================================================
# SCENARIO 4: Related Party Transactions
# =============================================================================
print("\n\n" + "=" * 80)
print("SCENARIO 4: Complex Related Party Transactions")
print("=" * 80)

print("\n👤 Senior Associate: 'The client has numerous related party transactions. What's the proper disclosure format?'\n")

response = process_report_query("related party transactions disclosure format and requirements")

print("🤖 AI Assistant Response:")
print(response["response"])

print("\n📋 Related Party Disclosure Template:")
rp_template = DISCLOSURE_TEMPLATES["RELATED_PARTIES"]
print(f"\nTitle: {rp_template['title']}")
print("\nKey Elements Included:")
print("   ✓ Identification of controlling parties")
print("   ✓ Transaction summary table")
print("   ✓ Outstanding balances")
print("   ✓ Key management personnel compensation")
print("   ✓ Terms and conditions statement")

# =============================================================================
# SCENARIO 5: Compilation Report for Small Client
# =============================================================================
print("\n\n" + "=" * 80)
print("SCENARIO 5: Small Client Needs Compilation Report")
print("=" * 80)

print("\n👤 Partner: 'We have a small client who doesn't need a full audit. They want compiled financial statements. What's involved?'\n")

response = process_report_query("compilation report requirements and format")

print("🤖 AI Assistant Response:")
print(response["response"])

print("\n📄 Compilation Report Template Available:")
compilation = REPORT_TEMPLATES["COMPILATION_REPORT"]
print(f"\nTitle: {compilation['title']}")
print(f"Sections: {len(compilation['sections'])}")
print("\nKey Sections:")
for section in compilation["sections"]:
    print(f"   • {section['title']}")

# =============================================================================
# SCENARIO 6: Management Letter Preparation
# =============================================================================
print("\n\n" + "=" * 80)
print("SCENARIO 6: Preparing Management Letter")
print("=" * 80)

print("\n👤 Manager: 'We identified several control weaknesses during the audit. I need to prepare a management letter.'\n")

response = process_report_query("management letter format and how to present control weaknesses")

print("🤖 AI Assistant Response:")
print(response["response"])

print("\n✍️  Management Letter Structure:")
mgmt_letter = REPORT_TEMPLATES["MANAGEMENT_LETTER"]
print(f"Sections: {len(mgmt_letter['sections'])}")
for section in mgmt_letter["sections"]:
    print(f"   {section['section'].upper()}: {section['title']}")

# =============================================================================
# SCENARIO 7: Accessing Knowledge Bank
# =============================================================================
print("\n\n" + "=" * 80)
print("SCENARIO 7: Accessing Integrated Knowledge Bank")
print("=" * 80)

print("\n👤 Staff Auditor: 'I need quick reference to audit and accounting standards while writing my report.'\n")

print("🤖 AI Assistant: Knowledge Bank Available:")
print(f"\nTotal Sources: {len(REPORT_KNOWLEDGE_BASE)}")

for source, content in REPORT_KNOWLEDGE_BASE.items():
    print(f"\n📚 {source} Knowledge:")
    if isinstance(content, dict):
        for topic, details in list(content.items())[:3]:  # Show first 3 topics
            title = details.get("title", topic) if isinstance(details, dict) else topic
            print(f"   • {title}")

# =============================================================================
# SCENARIO 8: Revenue Recognition Disclosure
# =============================================================================
print("\n\n" + "=" * 80)
print("SCENARIO 8: Revenue Recognition Disclosure (IFRS 15)")
print("=" * 80)

print("\n👤 Senior: 'The client has multiple revenue streams. How should I structure the revenue recognition policy note?'\n")

response = process_report_query("revenue recognition disclosure IFRS 15")

print("🤖 AI Assistant Response:")
print(response["response"])

# =============================================================================
# SCENARIO 9: Tax Disclosures
# =============================================================================
print("\n\n" + "=" * 80)
print("SCENARIO 9: Tax Disclosure Requirements")
print("=" * 80)

print("\n👤 Auditor: 'What should I include in the income tax note?'\n")

response = process_report_query("income tax disclosure requirements IAS 12")

print("🤖 AI Assistant Response:")
print(response["response"])

# =============================================================================
# SCENARIO 10: Property, Plant & Equipment
# =============================================================================
print("\n\n" + "=" * 80)
print("SCENARIO 10: Property, Plant & Equipment Disclosure")
print("=" * 80)

print("\n👤 Associate: 'I need the fixed asset note template with movement schedule.'\n")

print("🤖 AI Assistant: Property, Plant & Equipment Template:")
ppe_template = DISCLOSURE_TEMPLATES["PROPERTY_PLANT_EQUIPMENT"]
print(f"\nTitle: {ppe_template['title']}")
print("\n📊 Template Includes:")
print("   ✓ Cost movement schedule (by category)")
print("   ✓ Accumulated depreciation movements")
print("   ✓ Net book value by category")
print("   ✓ Current and prior year comparatives")

if "additional_disclosures" in ppe_template:
    print("\n   Additional Disclosures to Consider:")
    for disclosure in ppe_template["additional_disclosures"]:
        print(f"      • {disclosure}")

# =============================================================================
# Summary Statistics
# =============================================================================
print("\n\n" + "=" * 80)
print("MODULE STATISTICS")
print("=" * 80)

print(f"""
📊 Available Resources:

   Report Templates:        {len(REPORT_TEMPLATES)} types
   Disclosure Templates:    {len(DISCLOSURE_TEMPLATES)} categories
   Knowledge Sources:       {len(REPORT_KNOWLEDGE_BASE)} domains
   
   Audit Standards:         {len(REPORT_KNOWLEDGE_BASE.get('AUDIT', {}))} standards
   Accounting Standards:    {len(REPORT_KNOWLEDGE_BASE.get('ACCOUNTING', {}).get('ifrs', {}).get('key_standards', {}))} IFRS/IAS
   
🎯 Key Features:

   ✓ AI-powered query processing
   ✓ Natural language understanding
   ✓ Context-aware suggestions
   ✓ Cross-referenced standards
   ✓ Professional templates
   ✓ Real-time guidance
   ✓ Knowledge bank integration
   ✓ Voice input support (ready)

🚀 Benefits:

   ⚡ Faster report preparation
   📈 Improved quality and consistency
   🎓 Learning tool for junior staff
   ✅ IFRS/ISA compliance built-in
   💾 Save disclosure notes during audit
   🤝 Partner review efficiency
""")

# =============================================================================
# Interactive Demo
# =============================================================================
print("\n" + "=" * 80)
print("TRY IT YOURSELF - Sample Queries")
print("=" * 80)

sample_queries = [
    "How to write an unmodified audit opinion?",
    "What should I include in accounting policies note?",
    "Going concern disclosure when there are material uncertainties?",
    "Related party disclosure requirements IAS 24?",
    "How to present key audit matters?",
    "Compilation report vs review report differences?",
    "Management letter format for internal control findings?",
    "Revenue recognition for subscription business IFRS 15?",
    "Tax reconciliation disclosure format?",
    "What's required for events after reporting period note?"
]

print("\n💬 Try asking any of these questions:")
for i, query in enumerate(sample_queries, 1):
    print(f"   {i:2}. {query}")

print("\n📱 API Endpoint: POST /api/v1/reports/ai-assistant")
print("   Voice & text input supported!")

print("\n" + "=" * 80)
print("DEMONSTRATION COMPLETE")
print("=" * 80)

print("""
🎉 The Report Writing Module is ready to assist you with:

   • Professional report templates
   • AI-powered guidance
   • IFRS/ISA compliant disclosures
   • Real-time question answering
   • Knowledge bank integration
   • Efficient workflow

💡 Remember: Templates are starting points. Always apply professional
   judgment and customize for client-specific circumstances.

📚 For full documentation, see: REPORT_WRITING_GUIDE.md

Happy Reporting! 🚀
""")
