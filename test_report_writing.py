# test_report_writing.py - Comprehensive Test Suite for Report Writing Module
"""
Test suite for AI-powered report writing and templates module.
Tests all endpoints, templates, AI assistance, and knowledge bank integration.
"""

import sys
from datetime import date

# Test the report_writing module
print("=" * 80)
print("IFS CELERITAS - REPORT WRITING MODULE TEST SUITE")
print("=" * 80)

def test_module_import():
    """Test 1: Verify module imports successfully"""
    print("\n[TEST 1] Module Import Test")
    try:
        import report_writing
        print("✓ report_writing module imported successfully")
        
        # Check key components
        assert hasattr(report_writing, 'router'), "Router not found"
        assert hasattr(report_writing, 'REPORT_TEMPLATES'), "REPORT_TEMPLATES not found"
        assert hasattr(report_writing, 'DISCLOSURE_TEMPLATES'), "DISCLOSURE_TEMPLATES not found"
        assert hasattr(report_writing, 'REPORT_KNOWLEDGE_BASE'), "REPORT_KNOWLEDGE_BASE not found"
        
        print("✓ All key components present")
        return True
    except Exception as e:
        print(f"✗ Import failed: {e}")
        return False


def test_report_templates():
    """Test 2: Verify report templates structure"""
    print("\n[TEST 2] Report Templates Structure Test")
    try:
        from report_writing import REPORT_TEMPLATES, ReportType
        
        # Check template types
        expected_types = ["AUDIT_REPORT", "COMPILATION_REPORT", "MANAGEMENT_LETTER"]
        for report_type in expected_types:
            assert report_type in REPORT_TEMPLATES, f"{report_type} template missing"
            print(f"✓ {report_type} template found")
        
        # Check audit report structure
        audit_template = REPORT_TEMPLATES["AUDIT_REPORT"]["unmodified_opinion"]
        assert "title" in audit_template, "Title missing from audit template"
        assert "sections" in audit_template, "Sections missing from audit template"
        
        required_sections = ["opinion", "basis_for_opinion", "management_responsibility", "auditor_responsibility"]
        sections = [s["section"] for s in audit_template["sections"]]
        for req_section in required_sections:
            assert req_section in sections, f"Required section {req_section} missing"
        
        print(f"✓ Audit report has all required sections")
        
        # Check compilation report
        compilation = REPORT_TEMPLATES["COMPILATION_REPORT"]
        assert "sections" in compilation, "Compilation sections missing"
        print("✓ Compilation report template complete")
        
        return True
    except Exception as e:
        print(f"✗ Template test failed: {e}")
        return False


def test_disclosure_templates():
    """Test 3: Verify disclosure note templates"""
    print("\n[TEST 3] Disclosure Templates Test")
    try:
        from report_writing import DISCLOSURE_TEMPLATES, DisclosureCategory
        
        # Check key disclosure categories
        expected_categories = [
            "ACCOUNTING_POLICIES",
            "PROPERTY_PLANT_EQUIPMENT",
            "RELATED_PARTIES",
            "GOING_CONCERN"
        ]
        
        for category in expected_categories:
            assert category in DISCLOSURE_TEMPLATES, f"{category} template missing"
            template = DISCLOSURE_TEMPLATES[category]
            assert "title" in template, f"Title missing for {category}"
            print(f"✓ {category} disclosure template found")
        
        # Check accounting policies structure
        acc_policies = DISCLOSURE_TEMPLATES["ACCOUNTING_POLICIES"]
        assert "subsections" in acc_policies, "Subsections missing from accounting policies"
        
        subsections = ["basis_of_preparation", "revenue_recognition", "property_plant_equipment"]
        for subsection in subsections:
            assert subsection in acc_policies["subsections"], f"Subsection {subsection} missing"
        
        print("✓ Accounting policies subsections complete")
        
        # Check going concern template
        going_concern = DISCLOSURE_TEMPLATES["GOING_CONCERN"]
        assert going_concern.get("critical") == True, "Going concern not marked as critical"
        print("✓ Going concern template properly flagged")
        
        return True
    except Exception as e:
        print(f"✗ Disclosure templates test failed: {e}")
        return False


def test_knowledge_base():
    """Test 4: Verify knowledge bank integration"""
    print("\n[TEST 4] Knowledge Bank Integration Test")
    try:
        from report_writing import REPORT_KNOWLEDGE_BASE, KnowledgeSource
        
        # Check all knowledge sources
        expected_sources = ["AUDIT", "TAX", "ACCOUNTING", "ADVISORY"]
        for source in expected_sources:
            assert source in REPORT_KNOWLEDGE_BASE, f"{source} knowledge base missing"
            print(f"✓ {source} knowledge base found")
        
        # Check audit standards
        audit_kb = REPORT_KNOWLEDGE_BASE["AUDIT"]
        assert "isa_700" in audit_kb, "ISA 700 reference missing"
        assert "isa_705" in audit_kb, "ISA 705 reference missing"
        assert "isa_706" in audit_kb, "ISA 706 reference missing"
        print("✓ ISA standards references complete")
        
        # Check tax disclosures
        tax_kb = REPORT_KNOWLEDGE_BASE["TAX"]
        assert "tax_disclosures" in tax_kb, "Tax disclosures missing"
        print("✓ Tax knowledge available")
        
        # Check IFRS standards
        accounting_kb = REPORT_KNOWLEDGE_BASE["ACCOUNTING"]
        assert "ifrs" in accounting_kb, "IFRS reference missing"
        ifrs_standards = accounting_kb["ifrs"]["key_standards"]
        assert "IAS 1" in ifrs_standards, "IAS 1 missing"
        assert "IFRS 15" in ifrs_standards, "IFRS 15 missing"
        print("✓ IFRS standards references complete")
        
        return True
    except Exception as e:
        print(f"✗ Knowledge base test failed: {e}")
        return False


def test_ai_query_processing():
    """Test 5: Verify AI assistant query processing"""
    print("\n[TEST 5] AI Query Processing Test")
    try:
        from report_writing import process_report_query
        
        # Test audit report query
        response = process_report_query("How do I write an audit report?")
        assert "response" in response, "Response missing"
        assert "suggestions" in response, "Suggestions missing"
        assert len(response["response"]) > 0, "Empty response"
        print("✓ Audit report query processed")
        
        # Test disclosure notes query
        response = process_report_query("disclosure notes requirements")
        assert "Disclosure Notes Guidance" in response["response"], "Disclosure guidance missing"
        assert len(response["suggestions"]) > 0, "No suggestions provided"
        print("✓ Disclosure notes query processed")
        
        # Test going concern query
        response = process_report_query("going concern assessment")
        assert "going concern" in response["response"].lower(), "Going concern info missing"
        assert "references" in response, "References missing"
        print("✓ Going concern query processed")
        
        # Test compilation report query
        response = process_report_query("compilation report format")
        assert "compilation" in response["response"].lower(), "Compilation info missing"
        print("✓ Compilation report query processed")
        
        # Test management letter query
        response = process_report_query("management letter template")
        assert "management letter" in response["response"].lower(), "Management letter info missing"
        print("✓ Management letter query processed")
        
        # Test related parties query
        response = process_report_query("related party disclosures")
        assert "related part" in response["response"].lower(), "Related party info missing"
        assert "IAS 24" in str(response), "IAS 24 reference missing"
        print("✓ Related party query processed")
        
        # Test revenue recognition query
        response = process_report_query("revenue recognition policy")
        assert "revenue" in response["response"].lower(), "Revenue info missing"
        assert "IFRS 15" in str(response), "IFRS 15 reference missing"
        print("✓ Revenue recognition query processed")
        
        # Test tax report query
        response = process_report_query("tax disclosures")
        assert "tax" in response["response"].lower(), "Tax info missing"
        print("✓ Tax report query processed")
        
        return True
    except Exception as e:
        print(f"✗ AI query processing test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_schemas():
    """Test 6: Verify Pydantic schemas"""
    print("\n[TEST 6] Pydantic Schemas Test")
    try:
        from report_writing import (
            ReportCreate, AIReportAssistantQuery, 
            DisclosureNoteCreate, ReportType, DisclosureCategory
        )
        
        # Test report creation schema
        report_data = {
            "engagement_id": 1,
            "report_type": ReportType.AUDIT_REPORT,
            "report_title": "Audit Report 2024",
            "year_end_date": date(2024, 12, 31),
            "applicable_framework": "IFRS"
        }
        report = ReportCreate(**report_data)
        assert report.engagement_id == 1, "Engagement ID mismatch"
        assert report.report_type == ReportType.AUDIT_REPORT, "Report type mismatch"
        print("✓ ReportCreate schema valid")
        
        # Test AI query schema
        query_data = {
            "query": "How to write audit report?",
            "report_type": ReportType.AUDIT_REPORT
        }
        query = AIReportAssistantQuery(**query_data)
        assert query.query == "How to write audit report?", "Query mismatch"
        print("✓ AIReportAssistantQuery schema valid")
        
        # Test disclosure note schema
        disclosure_data = {
            "report_id": 1,
            "category": DisclosureCategory.ACCOUNTING_POLICIES,
            "note_number": "1.1",
            "title": "Basis of Preparation",
            "content": "The financial statements have been prepared..."
        }
        disclosure = DisclosureNoteCreate(**disclosure_data)
        assert disclosure.category == DisclosureCategory.ACCOUNTING_POLICIES, "Category mismatch"
        print("✓ DisclosureNoteCreate schema valid")
        
        return True
    except Exception as e:
        print(f"✗ Schemas test failed: {e}")
        return False


def test_enums():
    """Test 7: Verify enumerations"""
    print("\n[TEST 7] Enumerations Test")
    try:
        from report_writing import ReportType, ReportStatus, DisclosureCategory, KnowledgeSource
        
        # Test ReportType
        report_types = [
            "AUDIT_REPORT", "REVIEW_REPORT", "COMPILATION_REPORT",
            "FINANCIAL_STATEMENTS", "TAX_REPORT", "ADVISORY_REPORT"
        ]
        for rt in report_types:
            assert hasattr(ReportType, rt), f"{rt} missing from ReportType"
        print(f"✓ ReportType enum complete ({len(report_types)} types)")
        
        # Test ReportStatus
        statuses = ["DRAFT", "IN_REVIEW", "PARTNER_REVIEW", "FINALIZED", "ISSUED"]
        for status in statuses:
            assert hasattr(ReportStatus, status), f"{status} missing from ReportStatus"
        print(f"✓ ReportStatus enum complete ({len(statuses)} statuses)")
        
        # Test DisclosureCategory
        categories = [
            "ACCOUNTING_POLICIES", "PROPERTY_PLANT_EQUIPMENT", "RELATED_PARTIES",
            "GOING_CONCERN", "REVENUE", "TAXATION"
        ]
        for category in categories:
            assert hasattr(DisclosureCategory, category), f"{category} missing"
        print(f"✓ DisclosureCategory enum complete ({len(categories)} categories)")
        
        # Test KnowledgeSource
        sources = ["AUDIT", "TAX", "ACCOUNTING", "ADVISORY"]
        for source in sources:
            assert hasattr(KnowledgeSource, source), f"{source} missing"
        print(f"✓ KnowledgeSource enum complete ({len(sources)} sources)")
        
        return True
    except Exception as e:
        print(f"✗ Enums test failed: {e}")
        return False


def test_router_endpoints():
    """Test 8: Verify router endpoints"""
    print("\n[TEST 8] Router Endpoints Test")
    try:
        from report_writing import router
        
        # Get all routes
        routes = [route.path for route in router.routes]
        
        # Expected endpoints
        expected_endpoints = [
            "/ai-assistant",
            "/templates",
            "/templates/{template_id}",
            "/disclosure-templates",
            "/disclosure-templates/{category}",
            "/generate-draft",
            "/suggest-content",
            "/knowledge-bank",
            "/save-disclosure",
            "/standards-reference"
        ]
        
        for endpoint in expected_endpoints:
            assert endpoint in routes, f"Endpoint {endpoint} missing"
            print(f"✓ Endpoint {endpoint} registered")
        
        print(f"\nTotal endpoints: {len(routes)}")
        return True
    except Exception as e:
        print(f"✗ Router endpoints test failed: {e}")
        return False


def test_template_completeness():
    """Test 9: Verify template completeness and quality"""
    print("\n[TEST 9] Template Completeness Test")
    try:
        from report_writing import REPORT_TEMPLATES, DISCLOSURE_TEMPLATES
        
        # Check audit report completeness
        audit = REPORT_TEMPLATES["AUDIT_REPORT"]["unmodified_opinion"]
        sections = audit["sections"]
        
        # Verify all sections have required content
        for section in sections:
            assert "section" in section, "Section identifier missing"
            assert "title" in section, f"Title missing for {section.get('section')}"
            assert "content" in section, f"Content missing for {section.get('section')}"
            
            # Check content length (should be substantial)
            if section.get("required", False):
                assert len(section["content"]) > 100, f"Insufficient content in {section['section']}"
        
        print(f"✓ Audit report template has {len(sections)} sections, all complete")
        
        # Check disclosure templates have meaningful content
        for category, template in DISCLOSURE_TEMPLATES.items():
            assert "title" in template, f"Title missing for {category}"
            
            if "template" in template:
                assert len(template["template"]) > 100, f"Insufficient content in {category}"
            elif "subsections" in template:
                assert len(template["subsections"]) > 0, f"No subsections in {category}"
        
        print(f"✓ All {len(DISCLOSURE_TEMPLATES)} disclosure templates have substantial content")
        
        return True
    except Exception as e:
        print(f"✗ Template completeness test failed: {e}")
        return False


def test_real_world_scenarios():
    """Test 10: Real-world usage scenarios"""
    print("\n[TEST 10] Real-World Scenarios Test")
    try:
        from report_writing import process_report_query, REPORT_TEMPLATES, DISCLOSURE_TEMPLATES
        
        # Scenario 1: Auditor preparing first audit report
        print("\n  Scenario 1: New auditor needs audit report guidance")
        response = process_report_query("I'm new to auditing, how do I structure an audit report?")
        assert len(response["response"]) > 200, "Insufficient guidance"
        assert len(response["suggestions"]) >= 3, "Not enough suggestions"
        print("  ✓ Comprehensive guidance provided")
        
        # Scenario 2: Preparing disclosure notes during audit
        print("\n  Scenario 2: Preparing disclosure notes during fieldwork")
        policies_template = DISCLOSURE_TEMPLATES["ACCOUNTING_POLICIES"]
        assert "subsections" in policies_template, "No subsections"
        assert len(policies_template["subsections"]) >= 3, "Insufficient subsections"
        print("  ✓ Multiple disclosure subsections available")
        
        # Scenario 3: Going concern issue identified
        print("\n  Scenario 3: Material uncertainty about going concern")
        response = process_report_query("client has going concern issues, what should I include?")
        assert "material uncertain" in response["response"].lower(), "Material uncertainty not addressed"
        assert "ISA 570" in str(response), "ISA 570 not referenced"
        print("  ✓ Going concern guidance comprehensive")
        
        # Scenario 4: Partner reviewing management letter
        print("\n  Scenario 4: Partner needs management letter template")
        mgmt_letter = REPORT_TEMPLATES["MANAGEMENT_LETTER"]
        assert "sections" in mgmt_letter, "Sections missing"
        sections = [s["section"] for s in mgmt_letter["sections"]]
        assert "findings" in sections, "Findings section missing"
        print("  ✓ Management letter template complete")
        
        # Scenario 5: Compilation engagement (smaller client)
        print("\n  Scenario 5: Small client needs compilation report")
        compilation = REPORT_TEMPLATES["COMPILATION_REPORT"]
        sections = [s["title"] for s in compilation["sections"]]
        assert any("assurance" in s.lower() for s in sections), "Assurance disclaimer missing"
        print("  ✓ Compilation report has no-assurance disclaimer")
        
        # Scenario 6: Related party transactions disclosure
        print("\n  Scenario 6: Complex related party transactions")
        rp_template = DISCLOSURE_TEMPLATES["RELATED_PARTIES"]
        assert "template" in rp_template, "Template missing"
        assert "key management" in rp_template["template"].lower(), "KMP compensation missing"
        print("  ✓ Related party template comprehensive")
        
        return True
    except Exception as e:
        print(f"✗ Real-world scenarios test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_all_tests():
    """Run all tests and provide summary"""
    print("\n" + "=" * 80)
    print("STARTING COMPREHENSIVE TEST SUITE")
    print("=" * 80)
    
    tests = [
        ("Module Import", test_module_import),
        ("Report Templates Structure", test_report_templates),
        ("Disclosure Templates", test_disclosure_templates),
        ("Knowledge Bank Integration", test_knowledge_base),
        ("AI Query Processing", test_ai_query_processing),
        ("Pydantic Schemas", test_schemas),
        ("Enumerations", test_enums),
        ("Router Endpoints", test_router_endpoints),
        ("Template Completeness", test_template_completeness),
        ("Real-World Scenarios", test_real_world_scenarios)
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"\n✗ {test_name} encountered error: {e}")
            results.append((test_name, False))
    
    # Print summary
    print("\n" + "=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status:10} {test_name}")
    
    print("-" * 80)
    print(f"Total: {passed}/{total} tests passed ({100*passed//total}% success rate)")
    
    if passed == total:
        print("\n🎉 ALL TESTS PASSED! Report Writing Module is fully functional.")
    else:
        print(f"\n⚠️  {total - passed} test(s) failed. Please review above output.")
    
    print("=" * 80)


if __name__ == "__main__":
    run_all_tests()
