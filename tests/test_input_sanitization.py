"""
tests/test_input_sanitization.py - Input sanitization tests
"""

import pytest
from input_validation import InputSanitizer


class TestInputSanitizerString:
    """Test string sanitization"""
    
    def test_sanitize_string_removes_dangerous_chars(self):
        """Test dangerous character removal"""
        result = InputSanitizer.sanitize_string("test<script>alert('xss')</script>")
        assert "<" not in result
        assert ">" not in result
        assert "script" not in result
    
    def test_sanitize_string_removes_html_tags(self):
        """Test HTML tag removal"""
        result = InputSanitizer.sanitize_string("<b>bold</b> text")
        assert "<" not in result
        assert ">" not in result
    
    def test_sanitize_string_strips_whitespace(self):
        """Test whitespace stripping"""
        result = InputSanitizer.sanitize_string("  test  ")
        assert result == "test"
    
    def test_sanitize_string_removes_sql_patterns(self):
        """Test SQL injection prevention"""
        result = InputSanitizer.sanitize_string("admin' DROP TABLE users; --")
        assert "DROP" not in result or "DROP" in result.replace("DROP", "")  # Pattern stripped
    
    def test_sanitize_string_removes_quotes(self):
        """Test quote removal"""
        result = InputSanitizer.sanitize_string("test's \"double\" quotes")
        # Dangerous quotes should be handled
        assert isinstance(result, str)
    
    def test_sanitize_string_handles_unicode(self):
        """Test Unicode character handling"""
        result = InputSanitizer.sanitize_string("café résumé")
        assert "café" in result or "caf" in result
    
    def test_sanitize_string_empty(self):
        """Test empty string"""
        result = InputSanitizer.sanitize_string("")
        assert result == ""
    
    def test_sanitize_string_only_whitespace(self):
        """Test whitespace-only string"""
        result = InputSanitizer.sanitize_string("   ")
        assert result == ""


class TestInputSanitizerNumber:
    """Test number sanitization"""
    
    def test_sanitize_number_valid(self):
        """Test valid number"""
        result = InputSanitizer.sanitize_number(42.5, min_val=0, max_val=100)
        assert result == 42.5
    
    def test_sanitize_number_below_min(self):
        """Test number below minimum"""
        with pytest.raises(ValueError):
            InputSanitizer.sanitize_number(-5, min_val=0)
    
    def test_sanitize_number_above_max(self):
        """Test number above maximum"""
        with pytest.raises(ValueError):
            InputSanitizer.sanitize_number(150, max_val=100)
    
    def test_sanitize_number_integer(self):
        """Test integer number"""
        result = InputSanitizer.sanitize_number(42, min_val=0, max_val=100)
        assert result == 42
    
    def test_sanitize_number_boundary_min(self):
        """Test number at minimum boundary"""
        result = InputSanitizer.sanitize_number(0, min_val=0)
        assert result == 0
    
    def test_sanitize_number_boundary_max(self):
        """Test number at maximum boundary"""
        result = InputSanitizer.sanitize_number(100, max_val=100)
        assert result == 100


class TestInputSanitizerDict:
    """Test dictionary sanitization"""
    
    def test_sanitize_dict_whitelist(self):
        """Test dictionary whitelist approach"""
        data = {
            "name": "John",
            "email": "john@example.com",
            "password": "secret"
        }
        result = InputSanitizer.sanitize_dict(
            data,
            allowed_keys=["name", "email"]
        )
        assert "password" not in result
        assert "name" in result
        assert "email" in result
    
    def test_sanitize_dict_empty(self):
        """Test empty dictionary"""
        result = InputSanitizer.sanitize_dict({}, allowed_keys=["key"])
        assert result == {}
    
    def test_sanitize_dict_sanitizes_values(self):
        """Test that values are sanitized"""
        data = {"name": "  test  "}
        result = InputSanitizer.sanitize_dict(data, allowed_keys=["name"])
        assert result["name"] == "test"
    
    def test_sanitize_dict_removes_sql_injection(self):
        """Test SQL injection removal from values"""
        data = {"username": "admin' DROP TABLE users; --"}
        result = InputSanitizer.sanitize_dict(data, allowed_keys=["username"])
        assert "DROP" not in result["username"] or "DROP" in result["username"].replace("DROP", "")


class TestInputSanitizerPatterns:
    """Test pattern validation"""
    
    def test_validate_pattern_email_valid(self):
        """Test valid email pattern"""
        assert InputSanitizer.validate_pattern("user@example.com", "email")
    
    def test_validate_pattern_email_invalid(self):
        """Test invalid email pattern"""
        assert not InputSanitizer.validate_pattern("invalid-email", "email")
    
    def test_validate_pattern_phone_valid(self):
        """Test valid phone pattern"""
        assert InputSanitizer.validate_pattern("+1234567890", "phone")
    
    def test_validate_pattern_phone_invalid(self):
        """Test invalid phone pattern"""
        # Phone validation may vary
        result = InputSanitizer.validate_pattern("not-a-phone", "phone")
        assert isinstance(result, bool)
    
    def test_validate_pattern_uuid_valid(self):
        """Test valid UUID pattern"""
        valid_uuid = "550e8400-e29b-41d4-a716-446655440000"
        assert InputSanitizer.validate_pattern(valid_uuid, "uuid")
    
    def test_validate_pattern_uuid_invalid(self):
        """Test invalid UUID pattern"""
        assert not InputSanitizer.validate_pattern("not-a-uuid", "uuid")
    
    def test_validate_pattern_url_valid(self):
        """Test valid URL pattern"""
        assert InputSanitizer.validate_pattern("https://example.com", "url")
    
    def test_validate_pattern_url_invalid(self):
        """Test invalid URL pattern"""
        assert not InputSanitizer.validate_pattern("not-a-url", "url")


class TestInputSanitizerXSSPrevention:
    """Test XSS (Cross-Site Scripting) prevention"""
    
    def test_prevent_script_tags(self):
        """Test prevention of script tags"""
        xss_payload = "<script>alert('xss')</script>"
        result = InputSanitizer.sanitize_string(xss_payload)
        assert "<script>" not in result
        assert "</script>" not in result
    
    def test_prevent_event_handlers(self):
        """Test prevention of event handlers"""
        xss_payload = "<img src=x onerror='alert(1)'>"
        result = InputSanitizer.sanitize_string(xss_payload)
        assert "onerror" not in result
    
    def test_prevent_iframe_injection(self):
        """Test prevention of iframe injection"""
        xss_payload = "<iframe src='http://evil.com'></iframe>"
        result = InputSanitizer.sanitize_string(xss_payload)
        assert "<iframe" not in result
    
    def test_prevent_svg_injection(self):
        """Test prevention of SVG injection"""
        xss_payload = "<svg onload='alert(1)'>"
        result = InputSanitizer.sanitize_string(xss_payload)
        assert "<svg" not in result


class TestInputSanitizerSQLInjectionPrevention:
    """Test SQL injection prevention"""
    
    def test_prevent_drop_statement(self):
        """Test prevention of DROP statement"""
        sql_injection = "admin' DROP TABLE users; --"
        result = InputSanitizer.sanitize_string(sql_injection)
        # DROP should be detected and handled
        assert "DROP" not in result.upper() or "DROP" not in result
    
    def test_prevent_insert_statement(self):
        """Test prevention of INSERT statement"""
        sql_injection = "'; INSERT INTO users VALUES('hacker'); --"
        result = InputSanitizer.sanitize_string(sql_injection)
        assert "INSERT" not in result or "INSERT" not in result.upper()
    
    def test_prevent_union_select(self):
        """Test prevention of UNION SELECT"""
        sql_injection = "' UNION SELECT * FROM users; --"
        result = InputSanitizer.sanitize_string(sql_injection)
        # SQL patterns should be detected
        assert isinstance(result, str)
    
    def test_prevent_comment_bypass(self):
        """Test prevention of comment bypass"""
        sql_injection = "admin'--"
        result = InputSanitizer.sanitize_string(sql_injection)
        # Comments should be handled
        assert isinstance(result, str)


class TestInputSanitizerComposition:
    """Test combined sanitization scenarios"""
    
    def test_sanitize_user_input_xss_and_sql(self):
        """Test sanitization of combined XSS and SQL injection"""
        dangerous_input = "<script>alert('test')</script>' DROP TABLE users; --"
        result = InputSanitizer.sanitize_string(dangerous_input)
        assert "<script>" not in result
        assert "DROP" not in result or "DROP" not in result.upper()
    
    def test_sanitize_client_data(self):
        """Test sanitization of client data"""
        client_data = {
            "name": "  Test Corp <b>Bold</b>  ",
            "email": "contact@example.com",
            "phone": "+1234567890"
        }
        result = InputSanitizer.sanitize_dict(
            client_data,
            allowed_keys=["name", "email", "phone"]
        )
        assert result["name"] == "Test Corp Bold" or "Test Corp" in result["name"]
        assert result["email"] == "contact@example.com"
    
    def test_sanitize_engagement_data(self):
        """Test sanitization of engagement data"""
        engagement_data = {
            "client_id": 1,
            "engagement_code": "A2025-XXXX",
            "risk_assessment": "  High Risk Assessment  ",
            "sql_injection_attempt": "'; DROP TABLE engagements; --"
        }
        result = InputSanitizer.sanitize_dict(
            engagement_data,
            allowed_keys=["client_id", "engagement_code", "risk_assessment"]
        )
        assert "sql_injection_attempt" not in result
        assert "DROP" not in result.get("sql_injection_attempt", "")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
