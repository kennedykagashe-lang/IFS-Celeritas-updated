"""
tests/test_field_validation.py - Field Validator unit tests
"""

import pytest
from error_handling import FieldValidator, ValidationError


class TestFieldValidatorEmail:
    """Test email validation"""
    
    def test_validate_email_valid(self):
        """Test valid email validation"""
        email = FieldValidator.validate_email("user@example.com")
        assert email == "user@example.com"
    
    def test_validate_email_with_plus(self):
        """Test email with plus addressing"""
        email = FieldValidator.validate_email("user+tag@example.com")
        assert email == "user+tag@example.com"
    
    def test_validate_email_invalid_no_at(self):
        """Test invalid email without @"""
        with pytest.raises(ValidationError) as exc_info:
            FieldValidator.validate_email("invalid-email")
        assert "email" in exc_info.value.message.lower()
    
    def test_validate_email_invalid_no_domain(self):
        """Test invalid email without domain"""
        with pytest.raises(ValidationError):
            FieldValidator.validate_email("user@")
    
    def test_validate_email_invalid_no_local(self):
        """Test invalid email without local part"""
        with pytest.raises(ValidationError):
            FieldValidator.validate_email("@example.com")


class TestFieldValidatorString:
    """Test string validation"""
    
    def test_validate_not_empty_valid(self):
        """Test non-empty string"""
        result = FieldValidator.validate_not_empty("test", "field")
        assert result == "test"
    
    def test_validate_not_empty_empty_string(self):
        """Test empty string raises error"""
        with pytest.raises(ValidationError) as exc_info:
            FieldValidator.validate_not_empty("", "name")
        assert "name" in exc_info.value.message
        assert "empty" in exc_info.value.message.lower()
    
    def test_validate_not_empty_whitespace(self):
        """Test whitespace-only string"""
        with pytest.raises(ValidationError):
            FieldValidator.validate_not_empty("   ", "field")


class TestFieldValidatorLength:
    """Test length validation"""
    
    def test_validate_length_valid(self):
        """Test valid length"""
        result = FieldValidator.validate_length("test", "field", min_len=2, max_len=10)
        assert result == "test"
    
    def test_validate_length_too_short(self):
        """Test string too short"""
        with pytest.raises(ValidationError) as exc_info:
            FieldValidator.validate_length("a", "name", min_len=2)
        assert "length" in exc_info.value.message.lower()
        assert "minimum" in exc_info.value.message.lower() or "2" in exc_info.value.message
    
    def test_validate_length_too_long(self):
        """Test string too long"""
        with pytest.raises(ValidationError) as exc_info:
            FieldValidator.validate_length("a" * 101, "name", max_len=100)
        assert "length" in exc_info.value.message.lower()
        assert "maximum" in exc_info.value.message.lower() or "100" in exc_info.value.message
    
    def test_validate_length_exact_min(self):
        """Test string exactly at minimum"""
        result = FieldValidator.validate_length("ab", "field", min_len=2)
        assert result == "ab"
    
    def test_validate_length_exact_max(self):
        """Test string exactly at maximum"""
        result = FieldValidator.validate_length("a" * 100, "field", max_len=100)
        assert result == "a" * 100


class TestFieldValidatorNumber:
    """Test number validation"""
    
    def test_validate_number_range_valid(self):
        """Test valid number"""
        result = FieldValidator.validate_number_range(15, "age", min_val=0, max_val=120)
        assert result == 15
    
    def test_validate_number_range_below_min(self):
        """Test number below minimum"""
        with pytest.raises(ValidationError) as exc_info:
            FieldValidator.validate_number_range(-5, "age", min_val=0)
        assert "range" in exc_info.value.message.lower() or "minimum" in exc_info.value.message.lower()
    
    def test_validate_number_range_above_max(self):
        """Test number above maximum"""
        with pytest.raises(ValidationError) as exc_info:
            FieldValidator.validate_number_range(150, "age", max_val=120)
        assert "range" in exc_info.value.message.lower() or "maximum" in exc_info.value.message.lower()
    
    def test_validate_number_range_float(self):
        """Test float number validation"""
        result = FieldValidator.validate_number_range(42.5, "hours", min_val=0, max_val=100)
        assert result == 42.5
    
    def test_validate_number_range_exact_min(self):
        """Test number exactly at minimum"""
        result = FieldValidator.validate_number_range(0, "value", min_val=0)
        assert result == 0
    
    def test_validate_number_range_exact_max(self):
        """Test number exactly at maximum"""
        result = FieldValidator.validate_number_range(100, "value", max_val=100)
        assert result == 100


class TestFieldValidatorEnum:
    """Test enum validation"""
    
    def test_validate_enum_valid(self):
        """Test valid enum value"""
        result = FieldValidator.validate_enum(
            "Partner",
            "role",
            ["Partner", "Manager", "Associate"]
        )
        assert result == "Partner"
    
    def test_validate_enum_invalid(self):
        """Test invalid enum value"""
        with pytest.raises(ValidationError) as exc_info:
            FieldValidator.validate_enum(
                "InvalidRole",
                "role",
                ["Partner", "Manager", "Associate"]
            )
        assert "role" in exc_info.value.message
        assert "invalid" in exc_info.value.message.lower() or "not" in exc_info.value.message.lower()
    
    def test_validate_enum_case_sensitive(self):
        """Test enum is case sensitive"""
        with pytest.raises(ValidationError):
            FieldValidator.validate_enum(
                "partner",  # lowercase
                "role",
                ["Partner", "Manager", "Associate"]
            )
    
    def test_validate_enum_single_option(self):
        """Test single enum option"""
        result = FieldValidator.validate_enum("Only", "choice", ["Only"])
        assert result == "Only"


class TestFieldValidatorDateFormat:
    """Test date format validation"""
    
    def test_validate_date_format_valid(self):
        """Test valid date format"""
        result = FieldValidator.validate_date_format("2025-11-27", "%Y-%m-%d")
        assert result == "2025-11-27"
    
    def test_validate_date_format_invalid(self):
        """Test invalid date format"""
        with pytest.raises(ValidationError) as exc_info:
            FieldValidator.validate_date_format("27-11-2025", "%Y-%m-%d")
        assert "date" in exc_info.value.message.lower() or "format" in exc_info.value.message.lower()
    
    def test_validate_date_format_invalid_date(self):
        """Test invalid date values"""
        with pytest.raises(ValidationError):
            FieldValidator.validate_date_format("2025-13-32", "%Y-%m-%d")


class TestFieldValidatorComposition:
    """Test validation of complex scenarios"""
    
    def test_validate_client_name(self):
        """Test client name validation (2-100 chars)"""
        # Valid names
        FieldValidator.validate_length("AB", "name", min_len=2, max_len=100)
        FieldValidator.validate_length("Test Company Inc.", "name", min_len=2, max_len=100)
        
        # Invalid names
        with pytest.raises(ValidationError):
            FieldValidator.validate_length("A", "name", min_len=2, max_len=100)
        
        with pytest.raises(ValidationError):
            FieldValidator.validate_length("A" * 101, "name", min_len=2, max_len=100)
    
    def test_validate_billing_hours(self):
        """Test billing hours validation (0 < hours < 24)"""
        # Valid hours
        FieldValidator.validate_number_range(1.0, "hours", min_val=0.01, max_val=23.99)
        FieldValidator.validate_number_range(8.5, "hours", min_val=0.01, max_val=23.99)
        
        # Invalid hours
        with pytest.raises(ValidationError):
            FieldValidator.validate_number_range(0, "hours", min_val=0.01)
        
        with pytest.raises(ValidationError):
            FieldValidator.validate_number_range(24, "hours", max_val=23.99)
    
    def test_validate_engagement_status(self):
        """Test engagement status validation"""
        valid_statuses = ["Planning", "Risk Assessment", "Quality Control Complete"]
        
        # Valid status
        FieldValidator.validate_enum("Planning", "status", valid_statuses)
        
        # Invalid status
        with pytest.raises(ValidationError):
            FieldValidator.validate_enum("Invalid", "status", valid_statuses)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
