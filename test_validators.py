# test_validators.py - Unit Tests for Input Validators & Sanitizers

import pytest
from input_validation import (
    InputSanitizer,
    QueryParamValidator,
    RequestValidator
)
from error_handling import ValidationError, FieldValidator


class TestInputSanitizer:
    """Test InputSanitizer class methods"""
    
    def test_sanitize_string_basic(self):
        """Test basic string sanitization"""
        # Normal string should be unchanged
        result = InputSanitizer.sanitize_string("John Doe")
        assert result == "John Doe"
    
    def test_sanitize_string_strips_whitespace(self):
        """Test that sanitizer strips leading/trailing whitespace"""
        result = InputSanitizer.sanitize_string("  Hello World  ")
        assert result == "Hello World"
    
    def test_sanitize_string_removes_dangerous_chars(self):
        """Test that dangerous characters are removed"""
        # Test single character removal
        assert "<" not in InputSanitizer.sanitize_string("Hello<World")
        assert ">" not in InputSanitizer.sanitize_string("Hello>World")
        assert '"' not in InputSanitizer.sanitize_string('Hello"World')
        assert "'" not in InputSanitizer.sanitize_string("Hello'World")
    
    def test_sanitize_string_prevents_sql_injection(self):
        """Test SQL injection prevention"""
        # DROP should be removed
        result = InputSanitizer.sanitize_string("DROP TABLE users")
        assert "DROP" not in result
        
        # SQL comments should be removed
        result = InputSanitizer.sanitize_string("SELECT * -- comment")
        assert "--" not in result
        
        result = InputSanitizer.sanitize_string("SELECT * /* comment */")
        assert "/*" not in result and "*/" not in result
    
    def test_sanitize_string_case_insensitive_sql(self):
        """Test case-insensitive SQL pattern detection"""
        result = InputSanitizer.sanitize_string("drop table users")
        assert "drop" not in result.lower() or result.lower().count("drop") == 0
    
    def test_sanitize_number_valid(self):
        """Test numeric sanitization with valid values"""
        assert InputSanitizer.sanitize_number("42") == 42.0
        assert InputSanitizer.sanitize_number(3.14) == 3.14
        assert InputSanitizer.sanitize_number("-10") == -10.0
    
    def test_sanitize_number_with_bounds(self):
        """Test numeric sanitization with min/max bounds"""
        # Valid value in range
        result = InputSanitizer.sanitize_number("5", min_val=0, max_val=10)
        assert result == 5.0
        
        # Test min bound
        with pytest.raises(ValueError):
            InputSanitizer.sanitize_number("-1", min_val=0)
        
        # Test max bound
        with pytest.raises(ValueError):
            InputSanitizer.sanitize_number("11", max_val=10)
    
    def test_sanitize_number_invalid(self):
        """Test numeric sanitization with invalid values"""
        with pytest.raises(ValueError):
            InputSanitizer.sanitize_number("not a number")
        
        with pytest.raises(ValueError):
            InputSanitizer.sanitize_number(None)
    
    def test_sanitize_dict_whitelist(self):
        """Test dictionary sanitization with whitelist"""
        data = {"name": "John", "email": "john@example.com", "password": "secret"}
        result = InputSanitizer.sanitize_dict(data, allowed_keys=["name", "email"])
        
        assert "name" in result
        assert "email" in result
        assert "password" not in result
    
    def test_sanitize_dict_without_whitelist(self):
        """Test dictionary sanitization without whitelist"""
        data = {"name": "John", "bio": "Hello<World"}
        result = InputSanitizer.sanitize_dict(data)
        
        # All keys should remain but string values should be sanitized
        assert "name" in result
        assert "bio" in result


class TestFieldValidator:
    """Test FieldValidator class methods"""
    
    def test_validate_email_valid(self):
        """Test email validation with valid emails"""
        valid_emails = [
            "user@example.com",
            "john.doe@company.co.uk",
            "test+tag@domain.org",
        ]
        
        for email in valid_emails:
            # Should not raise exception
            FieldValidator.validate_email(email)
    
    def test_validate_email_invalid(self):
        """Test email validation with invalid emails"""
        invalid_emails = [
            "not-an-email",
            "@example.com",
            "user@",
            "user @example.com",
            "",
        ]
        
        for email in invalid_emails:
            with pytest.raises(ValidationError):
                FieldValidator.validate_email(email)
    
    def test_validate_string_length(self):
        """Test string length validation"""
        # Valid lengths
        FieldValidator.validate_string_length("John", min_length=2, max_length=10)
        
        # Too short
        with pytest.raises(ValidationError):
            FieldValidator.validate_string_length("A", min_length=2)
        
        # Too long
        with pytest.raises(ValidationError):
            FieldValidator.validate_string_length("A" * 11, max_length=10)
    
    def test_validate_number_range(self):
        """Test numeric range validation"""
        # Valid range
        FieldValidator.validate_number_range(5, min_val=0, max_val=10)
        
        # Below minimum
        with pytest.raises(ValidationError):
            FieldValidator.validate_number_range(-1, min_val=0)
        
        # Above maximum
        with pytest.raises(ValidationError):
            FieldValidator.validate_number_range(11, max_val=10)
    
    def test_validate_enum(self):
        """Test enum validation"""
        valid_values = ["ACTIVE", "INACTIVE", "PENDING"]
        
        # Valid value
        FieldValidator.validate_enum("ACTIVE", valid_values)
        
        # Invalid value
        with pytest.raises(ValidationError):
            FieldValidator.validate_enum("INVALID", valid_values)
    
    def test_validate_date_format(self):
        """Test date format validation"""
        # Valid date
        FieldValidator.validate_date_format("2024-01-15", format="%Y-%m-%d")
        
        # Invalid date
        with pytest.raises(ValidationError):
            FieldValidator.validate_date_format("15-01-2024", format="%Y-%m-%d")


class TestQueryParamValidator:
    """Test QueryParamValidator class methods"""
    
    def test_validate_pagination_valid(self):
        """Test pagination validation with valid values"""
        # Default values
        QueryParamValidator.validate_pagination(0, 10)
        
        # Custom values
        QueryParamValidator.validate_pagination(20, 50)
    
    def test_validate_pagination_invalid_skip(self):
        """Test pagination validation with invalid skip"""
        with pytest.raises(ValidationError):
            QueryParamValidator.validate_pagination(-1, 10)
    
    def test_validate_pagination_invalid_limit(self):
        """Test pagination validation with invalid limit"""
        # Limit too small
        with pytest.raises(ValidationError):
            QueryParamValidator.validate_pagination(0, 0)
        
        # Limit too large (>1000)
        with pytest.raises(ValidationError):
            QueryParamValidator.validate_pagination(0, 1001)
    
    def test_validate_sort_valid(self):
        """Test sort parameter validation with valid values"""
        allowed_fields = ["name", "email", "created_at"]
        
        # Normal sort
        QueryParamValidator.validate_sort("name", allowed_fields)
        
        # Descending sort
        QueryParamValidator.validate_sort("-name", allowed_fields)
    
    def test_validate_sort_invalid_field(self):
        """Test sort validation with invalid field"""
        allowed_fields = ["name", "email"]
        
        with pytest.raises(ValidationError):
            QueryParamValidator.validate_sort("invalid_field", allowed_fields)
    
    def test_validate_sort_extracts_field_correctly(self):
        """Test that sort field is extracted correctly from sort string"""
        allowed_fields = ["name", "email"]
        
        # Should not raise for valid field with prefix
        QueryParamValidator.validate_sort("-name", allowed_fields)


class TestRequestValidator:
    """Test RequestValidator class methods"""
    
    def test_validate_required_fields_present(self):
        """Test required fields validation when all present"""
        data = {"name": "John", "email": "john@example.com"}
        required = ["name", "email"]
        
        # Should not raise
        RequestValidator.validate_required_fields(data, required)
    
    def test_validate_required_fields_missing(self):
        """Test required fields validation when some are missing"""
        data = {"name": "John"}
        required = ["name", "email"]
        
        with pytest.raises(ValidationError):
            RequestValidator.validate_required_fields(data, required)
    
    def test_validate_required_fields_empty_string(self):
        """Test required fields validation with empty string"""
        data = {"name": "", "email": "john@example.com"}
        required = ["name", "email"]
        
        with pytest.raises(ValidationError):
            RequestValidator.validate_required_fields(data, required)
    
    def test_validate_conditional_fields_condition_met(self):
        """Test conditional fields validation when condition is true"""
        data = {"type": "audit", "materiality_benchmark": "revenue"}
        condition = lambda d: d.get("type") == "audit"
        required_if = ["materiality_benchmark"]
        
        # Should not raise
        RequestValidator.validate_conditional_fields(
            data, condition, required_if
        )
    
    def test_validate_conditional_fields_condition_not_met(self):
        """Test conditional fields validation when condition is false"""
        data = {"type": "tax"}
        condition = lambda d: d.get("type") == "audit"
        required_if = ["materiality_benchmark"]
        
        # Should not raise (condition not met, so no requirement)
        RequestValidator.validate_conditional_fields(
            data, condition, required_if
        )
    
    def test_validate_conditional_fields_missing_when_required(self):
        """Test conditional fields validation fails when required but missing"""
        data = {"type": "audit"}  # Missing materiality_benchmark
        condition = lambda d: d.get("type") == "audit"
        required_if = ["materiality_benchmark"]
        
        with pytest.raises(ValidationError):
            RequestValidator.validate_conditional_fields(
                data, condition, required_if
            )


# ============================================================================
# INTEGRATION TESTS
# ============================================================================

class TestValidationIntegration:
    """Test validators working together"""
    
    def test_full_client_creation_validation(self):
        """Test complete client creation validation flow"""
        # Valid client data
        data = {
            "name": "ABC Company",
            "email": "contact@abc.com",
            "industry": "Technology"
        }
        
        # Simulate validation flow
        RequestValidator.validate_required_fields(data, ["name", "email"])
        FieldValidator.validate_string_length(data["name"], min_length=2, max_length=100)
        FieldValidator.validate_email(data["email"])
        
        # All should pass without raising
        assert data["name"] == "ABC Company"
    
    def test_full_engagement_creation_validation(self):
        """Test complete engagement creation validation flow"""
        data = {
            "service_type": "Audit",
            "client_id": "123",
            "materiality_benchmark": "revenue"
        }
        
        # Validate required fields
        RequestValidator.validate_required_fields(
            data, ["service_type", "client_id"]
        )
        
        # Validate conditional field (materiality_benchmark required for Audit)
        condition = lambda d: d.get("service_type") == "Audit"
        RequestValidator.validate_conditional_fields(
            data, condition, ["materiality_benchmark"]
        )
        
        assert data["service_type"] == "Audit"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
