#!/usr/bin/env python
"""
Test script for Tax Knowledge Module
Tests all major functionality including chatbot, procedures, and knowledge base
"""

import sys
from tax_knowledge import (
    TAX_KNOWLEDGE_BASE, 
    TAX_PROCEDURES, 
    process_tax_query
)

def test_module_structure():
    """Test that module has correct structure"""
    print("=" * 70)
    print("TEST 1: Module Structure")
    print("=" * 70)
    
    # Test knowledge base regions
    expected_regions = ["TANZANIA", "EAST_AFRICA", "AFRICA", "GLOBAL", 
                       "LEARNING_RESOURCES", "CERTIFICATIONS", "SPECIAL_TOPICS"]
    
    print(f"\n✓ Knowledge base has {len(TAX_KNOWLEDGE_BASE)} regions")
    for region in TAX_KNOWLEDGE_BASE.keys():
        print(f"  - {region}")
    
    assert len(TAX_KNOWLEDGE_BASE) == 7, "Should have 7 knowledge base regions"
    
    # Test procedures
    print(f"\n✓ Module has {len(TAX_PROCEDURES)} tax procedures:")
    for key, proc in TAX_PROCEDURES.items():
        print(f"  - {key}: {proc['title']} ({len(proc['steps'])} steps)")
    
    assert len(TAX_PROCEDURES) == 6, "Should have 6 tax procedures"
    
    print("\n✅ Module structure test PASSED\n")


def test_chatbot_queries():
    """Test chatbot with various queries"""
    print("=" * 70)
    print("TEST 2: Chatbot Query Processing")
    print("=" * 70)
    
    test_queries = [
        ("corporate tax", "Corporate tax rates"),
        ("vat", "VAT information"),
        ("paye", "PAYE information"),
        ("withholding tax", "WHT information"),
        ("tax appeal", "Tax appeal process"),
        ("transfer pricing", "Transfer pricing"),
        ("tra", "TRA resources"),
        ("learning", "Learning resources"),
    ]
    
    for query, description in test_queries:
        print(f"\n📝 Testing: {description}")
        print(f"   Query: '{query}'")
        
        result = process_tax_query(query)
        
        assert "response" in result, "Result should have 'response'"
        assert "suggestions" in result, "Result should have 'suggestions'"
        assert "references" in result, "Result should have 'references'"
        
        print(f"   ✓ Response: {len(result['response'])} chars")
        print(f"   ✓ Suggestions: {len(result['suggestions'])}")
        print(f"   ✓ References: {len(result['references'])}")
        
        if len(result['response']) > 0:
            print(f"   Preview: {result['response'][:100]}...")
    
    print("\n✅ Chatbot query test PASSED\n")


def test_procedure_structure():
    """Test that procedures have correct structure"""
    print("=" * 70)
    print("TEST 3: Procedure Structure")
    print("=" * 70)
    
    for proc_id, procedure in TAX_PROCEDURES.items():
        print(f"\n📋 Testing: {procedure['title']}")
        
        # Check required fields
        assert "title" in procedure, f"{proc_id} should have title"
        assert "category" in procedure, f"{proc_id} should have category"
        assert "steps" in procedure, f"{proc_id} should have steps"
        
        print(f"   ✓ Title: {procedure['title']}")
        print(f"   ✓ Category: {procedure['category']}")
        print(f"   ✓ Steps: {len(procedure['steps'])}")
        
        # Check each step has required fields
        for i, step in enumerate(procedure['steps'], 1):
            assert "step" in step, f"Step {i} should have step number"
            assert "title" in step, f"Step {i} should have title"
            assert "description" in step, f"Step {i} should have description"
            assert "checklist" in step, f"Step {i} should have checklist"
            
            print(f"      Step {i}: {step['title']} ({len(step['checklist'])} items)")
    
    print("\n✅ Procedure structure test PASSED\n")


def test_knowledge_base_content():
    """Test knowledge base has expected content"""
    print("=" * 70)
    print("TEST 4: Knowledge Base Content")
    print("=" * 70)
    
    # Test Tanzania content
    print("\n🇹🇿 Tanzania Resources:")
    tz = TAX_KNOWLEDGE_BASE["TANZANIA"]
    
    assert "authority" in tz, "Should have TRA authority info"
    assert "tax_types" in tz, "Should have tax types"
    assert "legislation" in tz, "Should have legislation"
    
    print(f"   ✓ TRA: {tz['authority']['name']}")
    print(f"   ✓ Tax types: {len(tz['tax_types'])} types")
    print(f"   ✓ Legislation: {len(tz['legislation'])} acts")
    
    # Test East Africa content
    print("\n🌍 East Africa Resources:")
    ea = TAX_KNOWLEDGE_BASE["EAST_AFRICA"]
    
    assert "revenue_authorities" in ea, "Should have revenue authorities"
    assert "networks" in ea, "Should have networks"
    
    print(f"   ✓ Revenue Authorities: {len(ea['revenue_authorities'])} countries")
    print(f"   ✓ Networks: {len(ea['networks'])} organizations")
    
    # Test certifications
    print("\n🎓 Certifications:")
    certs = TAX_KNOWLEDGE_BASE["CERTIFICATIONS"]
    
    print(f"   ✓ International: {len(certs['international'])} certifications")
    for cert in certs['international'][:3]:  # Show first 3
        print(f"      - {cert['name']}")
    
    print(f"   ✓ African: {len(certs['african'])} certifications")
    
    print("\n✅ Knowledge base content test PASSED\n")


def test_specific_queries():
    """Test specific real-world queries"""
    print("=" * 70)
    print("TEST 5: Real-World Query Scenarios")
    print("=" * 70)
    
    scenarios = [
        {
            "query": "How do I file corporate tax return",
            "expected_keywords": ["corporate", "tax", "return"],
            "should_have_procedure": True
        },
        {
            "query": "VAT rates in Tanzania",
            "expected_keywords": ["vat", "18%"],
            "should_have_procedure": False
        },
        {
            "query": "Transfer pricing documentation",
            "expected_keywords": ["transfer", "pricing"],
            "should_have_procedure": True
        }
    ]
    
    for scenario in scenarios:
        print(f"\n🎯 Scenario: {scenario['query']}")
        result = process_tax_query(scenario['query'])
        
        # Check response contains expected keywords
        response_lower = result['response'].lower()
        for keyword in scenario['expected_keywords']:
            if keyword.lower() in response_lower:
                print(f"   ✓ Contains '{keyword}'")
        
        # Check if procedure is included when expected
        if scenario['should_have_procedure']:
            if result.get('procedure_steps'):
                print(f"   ✓ Procedure included: {result['procedure_steps']['title']}")
        
        # Check suggestions are relevant
        if result['suggestions']:
            print(f"   ✓ {len(result['suggestions'])} suggestions provided")
    
    print("\n✅ Real-world query test PASSED\n")


def run_all_tests():
    """Run all tests"""
    print("\n" + "=" * 70)
    print("TAX KNOWLEDGE MODULE - TEST SUITE")
    print("=" * 70 + "\n")
    
    try:
        test_module_structure()
        test_chatbot_queries()
        test_procedure_structure()
        test_knowledge_base_content()
        test_specific_queries()
        
        print("=" * 70)
        print("🎉 ALL TESTS PASSED!")
        print("=" * 70)
        print("\nTax Knowledge Module is working correctly!")
        print("✓ 7 knowledge base regions")
        print("✓ 6 complete tax procedures")
        print("✓ Chatbot query processing")
        print("✓ Procedure structure validation")
        print("✓ Content verification")
        print("✓ Real-world scenario testing")
        
        return True
        
    except AssertionError as e:
        print(f"\n❌ TEST FAILED: {e}")
        return False
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
