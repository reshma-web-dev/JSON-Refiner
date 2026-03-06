"""
JSON Refiner Advanced Edition - Complete Implementation with PDF Download
"""

import json
import re
import logging
from enum import Enum
from typing import Any, Dict, List, Optional, Union, Tuple
from datetime import datetime
import traceback
import tempfile
import os
import csv
from io import StringIO

# Core dependencies
import gradio as gr
import json5
from jsonschema import validate, ValidationError
from pydantic import BaseModel, Field

# PDF generation
try:
    from fpdf import FPDF
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False
    print("⚠️ fpdf not installed. PDF export will be disabled.")
    print("   Install with: pip install fpdf")

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ============================================================================
# MILESTONE 1: Environment Setup & Core Architecture
# ============================================================================

class CaseStyle(Enum):
    """Enum for supported case conversion styles"""
    SNAKE_CASE = "snake_case"
    CAMEL_CASE = "camelCase"
    KEBAB_CASE = "kebab-case"
    PASCAL_CASE = "PascalCase"

class TransformationRecord(BaseModel):
    """Pydantic model for transformation history"""
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())
    operation: str
    input_data: str
    output_data: str
    status: str
    error_message: Optional[str] = None

class JSONRefinerCore:
    """
    Core JSON processing engine with all transformation capabilities
    """
    
    def __init__(self):
        self.conversion_log = []
        self.validation_errors = []
        self.transformation_history: List[TransformationRecord] = []
        self.stats = {
            "total_processed": 0,
            "successful": 0,
            "failed": 0,
            "operations": {}
        }
    
    def _log_operation(self, operation: str, input_data: Any, output_data: Any, 
                      status: str = "success", error: Optional[str] = None):
        """Log transformation operation to history"""
        try:
            record = TransformationRecord(
                operation=operation,
                input_data=json.dumps(input_data, indent=2) if isinstance(input_data, (dict, list)) else str(input_data),
                output_data=json.dumps(output_data, indent=2) if isinstance(output_data, (dict, list)) else str(output_data),
                status=status,
                error_message=error
            )
            self.transformation_history.append(record)
            
            # Update stats
            self.stats["total_processed"] += 1
            if status == "success":
                self.stats["successful"] += 1
            else:
                self.stats["failed"] += 1
            
            op_key = operation
            self.stats["operations"][op_key] = self.stats["operations"].get(op_key, 0) + 1
            
        except Exception as e:
            logger.error(f"Error logging operation: {e}")
    
    def get_history(self) -> List[Dict]:
        """Get formatted transformation history"""
        return [record.dict() for record in self.transformation_history]
    
    def clear_history(self) -> str:
        """Clear transformation history"""
        count = len(self.transformation_history)
        self.transformation_history.clear()
        self.stats = {
            "total_processed": 0,
            "successful": 0,
            "failed": 0,
            "operations": {}
        }
        return f"✅ Cleared {count} history records"

# ============================================================================
# MILESTONE 2: Type Inference & Case Conversion System
# ============================================================================

class TypeInferenceSystem:
    """
    Automatic type inference for key-value pairs
    """
    
    @staticmethod
    def infer_type(value: str) -> Any:
        """
        Infer the correct data type from string value
        """
        if value is None:
            return None
            
        value = value.strip()
        
        # Handle empty strings
        if value == "":
            return ""
        
        # Boolean detection
        bool_patterns = {
            'true': True, 'false': False,
            'yes': True, 'no': False,
            'on': True, 'off': False,
            '1': True, '0': False,
            'y': True, 'n': False,
            't': True, 'f': False
        }
        
        if value.lower() in bool_patterns:
            return bool_patterns[value.lower()]
        
        # Null detection
        null_patterns = ['null', 'none', 'nil', 'undefined', 'n/a', 'na']
        if value.lower() in null_patterns:
            return None
        
        # Number detection (integers and floats)
        try:
            if '.' in value:
                return float(value)
            else:
                return int(value)
        except ValueError:
            pass
        
        # Array detection (JSON array format)
        if value.startswith('[') and value.endswith(']'):
            try:
                return json5.loads(value)
            except:
                pass
        
        # Object detection (JSON object format)
        if value.startswith('{') and value.endswith('}'):
            try:
                return json5.loads(value)
            except:
                pass
        
        # Default to string
        return value
    
    @staticmethod
    def parse_key_value_pairs(text: str) -> Dict[str, Any]:
        """
        Parse key-value pairs from text input
        Supports formats: key: value, key=value, key - value
        """
        result = {}
        lines = text.strip().split('\n')
        
        for line_num, line in enumerate(lines, 1):
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            
            # Try different separators
            separators = [':', '=', '-']
            parts = None
            
            for sep in separators:
                if sep in line:
                    parts = line.split(sep, 1)
                    break
            
            if parts and len(parts) == 2:
                key = parts[0].strip()
                value = parts[1].strip()
                
                # Infer type
                typed_value = TypeInferenceSystem.infer_type(value)
                result[key] = typed_value
            else:
                logger.warning(f"Line {line_num}: Could not parse - {line}")
        
        return result

class CaseConverter:
    """
    Case conversion utilities for different naming conventions
    """
    
    @staticmethod
    def to_snake_case(text: str) -> str:
        """Convert to snake_case"""
        # Replace non-alphanumeric with underscores
        text = re.sub(r'[^a-zA-Z0-9]', '_', text)
        # Convert to lowercase and remove multiple underscores
        text = re.sub(r'_+', '_', text.lower())
        # Remove leading/trailing underscores
        return text.strip('_')
    
    @staticmethod
    def to_camel_case(text: str) -> str:
        """Convert to camelCase"""
        # First convert to snake case to normalize
        snake = CaseConverter.to_snake_case(text)
        # Split and capitalize each part except first
        parts = snake.split('_')
        if len(parts) <= 1:
            return parts[0]
        
        return parts[0] + ''.join(p.capitalize() for p in parts[1:])
    
    @staticmethod
    def to_kebab_case(text: str) -> str:
        """Convert to kebab-case"""
        # Convert to snake case first, then replace underscores with hyphens
        snake = CaseConverter.to_snake_case(text)
        return snake.replace('_', '-')
    
    @staticmethod
    def to_pascal_case(text: str) -> str:
        """Convert to PascalCase"""
        # Convert to camel case first, then capitalize first letter
        camel = CaseConverter.to_camel_case(text)
        if not camel:
            return camel
        return camel[0].upper() + camel[1:]
    
    @staticmethod
    def convert_keys(obj: Any, case_style: CaseStyle) -> Any:
        """
        Recursively convert all keys in an object to the specified case style
        """
        if isinstance(obj, dict):
            new_dict = {}
            for key, value in obj.items():
                # Convert the key
                if case_style == CaseStyle.SNAKE_CASE:
                    new_key = CaseConverter.to_snake_case(key)
                elif case_style == CaseStyle.CAMEL_CASE:
                    new_key = CaseConverter.to_camel_case(key)
                elif case_style == CaseStyle.KEBAB_CASE:
                    new_key = CaseConverter.to_kebab_case(key)
                elif case_style == CaseStyle.PASCAL_CASE:
                    new_key = CaseConverter.to_pascal_case(key)
                else:
                    new_key = key
                
                # Recursively convert nested objects
                new_dict[new_key] = CaseConverter.convert_keys(value, case_style)
            return new_dict
        elif isinstance(obj, list):
            return [CaseConverter.convert_keys(item, case_style) for item in obj]
        else:
            return obj

# ============================================================================
# MILESTONE 3: Validation & Transformation Features
# ============================================================================

class JSONValidator:
    """
    JSON validation utilities
    """
    
    @staticmethod
    def validate_schema(data: Dict, schema: Dict) -> Tuple[bool, List[str]]:
        """
        Validate JSON data against JSON Schema
        """
        errors = []
        try:
            validate(instance=data, schema=schema)
            return True, ["✅ Schema validation passed"]
        except ValidationError as e:
            errors.append(f"❌ Schema validation error: {e.message}")
            return False, errors
        except Exception as e:
            errors.append(f"❌ Unexpected error: {str(e)}")
            return False, errors
    
    @staticmethod
    def check_required_fields(data: Dict, required_fields: str) -> Tuple[bool, List[str]]:
        """
        Check for presence of required fields
        """
        if not required_fields.strip():
            return True, ["✅ No required fields specified"]
        
        fields = [f.strip() for f in required_fields.split(',') if f.strip()]
        missing = [field for field in fields if field not in data]
        
        if missing:
            return False, [f"❌ Missing required fields: {', '.join(missing)}"]
        else:
            return True, ["✅ All required fields present"]
    
    @staticmethod
    def validate_json_string(json_str: str) -> Tuple[bool, Any, str]:
        """
        Validate if a string is valid JSON
        """
        try:
            data = json5.loads(json_str)
            return True, data, "✅ Valid JSON"
        except Exception as e:
            return False, None, f"❌ Invalid JSON: {str(e)}"

class JSONTransformer:
    """
    JSON transformation utilities
    """
    
    @staticmethod
    def flatten_json(obj: Any, parent_key: str = '', sep: str = '.') -> Dict:
        """
        Flatten nested JSON object to dot notation
        """
        items = []
        
        if isinstance(obj, dict):
            for key, value in obj.items():
                new_key = f"{parent_key}{sep}{key}" if parent_key else key
                
                if isinstance(value, dict):
                    items.extend(JSONTransformer.flatten_json(value, new_key, sep).items())
                elif isinstance(value, list):
                    # Handle lists with index notation
                    for i, item in enumerate(value):
                        list_key = f"{new_key}[{i}]"
                        if isinstance(item, (dict, list)):
                            items.extend(JSONTransformer.flatten_json(item, list_key, sep).items())
                        else:
                            items.append((list_key, item))
                else:
                    items.append((new_key, value))
        elif isinstance(obj, list):
            for i, item in enumerate(obj):
                new_key = f"{parent_key}[{i}]" if parent_key else str(i)
                if isinstance(item, (dict, list)):
                    items.extend(JSONTransformer.flatten_json(item, new_key, sep).items())
                else:
                    items.append((new_key, item))
        else:
            items.append((parent_key, obj))
        
        return dict(items)
    
    @staticmethod
    def unflatten_json(flat_dict: Dict, sep: str = '.') -> Dict:
        """
        Unflatten dot notation back to nested JSON
        """
        result = {}
        
        for key, value in flat_dict.items():
            parts = key.split(sep)
            current = result
            
            # Handle array notation [i]
            for i, part in enumerate(parts):
                # Check if this part contains array notation
                array_match = re.match(r'^(.*?)\[(\d+)\]$', part)
                
                if array_match:
                    # Handle array element
                    array_name, index = array_match.groups()
                    index = int(index)
                    
                    if array_name:
                        if array_name not in current:
                            current[array_name] = []
                        # Ensure list is long enough
                        while len(current[array_name]) <= index:
                            current[array_name].append({})
                        if i == len(parts) - 1:
                            current[array_name][index] = value
                        else:
                            if not isinstance(current[array_name][index], dict):
                                current[array_name][index] = {}
                            current = current[array_name][index]
                    else:
                        # Top-level array
                        if not isinstance(current, list):
                            # Convert to list if needed
                            if i == 0 and not current:
                                current = []
                                result = current
                        # Ensure list is long enough
                        while len(current) <= index:
                            current.append({})
                        if i == len(parts) - 1:
                            current[index] = value
                        else:
                            if not isinstance(current[index], dict):
                                current[index] = {}
                            current = current[index]
                else:
                    # Regular dictionary key
                    if i == len(parts) - 1:
                        current[part] = value
                    else:
                        if part not in current:
                            current[part] = {}
                        elif not isinstance(current[part], dict):
                            # Overwrite with dict if needed
                            current[part] = {}
                        current = current[part]
        
        return result
    
    @staticmethod
    def merge_objects(*objects: Dict) -> Dict:
        """
        Deep merge multiple JSON objects
        Later objects override earlier ones
        """
        result = {}
        
        for obj in objects:
            if obj:
                JSONTransformer._deep_merge(result, obj)
        
        return result
    
    @staticmethod
    def _deep_merge(target: Dict, source: Dict):
        """
        Helper method for deep merging
        """
        for key, value in source.items():
            if key in target:
                if isinstance(target[key], dict) and isinstance(value, dict):
                    JSONTransformer._deep_merge(target[key], value)
                elif isinstance(target[key], list) and isinstance(value, list):
                    target[key].extend(value)
                else:
                    target[key] = value
            else:
                target[key] = value
    
    @staticmethod
    def remove_nulls(obj: Any) -> Any:
        """
        Remove all null/None values from JSON object
        """
        if isinstance(obj, dict):
            return {
                key: JSONTransformer.remove_nulls(value)
                for key, value in obj.items()
                if value is not None
            }
        elif isinstance(obj, list):
            return [
                JSONTransformer.remove_nulls(item)
                for item in obj
                if item is not None
            ]
        else:
            return obj
    
    @staticmethod
    def get_statistics(obj: Any) -> Dict:
        """
        Generate detailed statistics about JSON object
        """
        stats = {
            "type": type(obj).__name__,
            "size_chars": len(json.dumps(obj)),
            "depth": 0,
            "key_count": 0,
            "array_count": 0,
            "object_count": 0,
            "string_count": 0,
            "number_count": 0,
            "boolean_count": 0,
            "null_count": 0,
            "max_array_length": 0
        }
        
        def analyze(item, depth=0):
            stats["depth"] = max(stats["depth"], depth)
            
            if isinstance(item, dict):
                stats["object_count"] += 1
                stats["key_count"] += len(item)
                for value in item.values():
                    analyze(value, depth + 1)
            elif isinstance(item, list):
                stats["array_count"] += 1
                stats["max_array_length"] = max(stats["max_array_length"], len(item))
                for value in item:
                    analyze(value, depth + 1)
            elif isinstance(item, str):
                stats["string_count"] += 1
            elif isinstance(item, (int, float)):
                stats["number_count"] += 1
            elif isinstance(item, bool):
                stats["boolean_count"] += 1
            elif item is None:
                stats["null_count"] += 1
        
        analyze(obj)
        return stats

# ============================================================================
# MILESTONE 4: Gradio Interface Development
# ============================================================================

class JSONRefinerApp:
    """
    Main application class integrating all components with Gradio
    """
    
    def __init__(self):
        self.core = JSONRefinerCore()
        self.type_inference = TypeInferenceSystem()
        self.case_converter = CaseConverter()
        self.validator = JSONValidator()
        self.transformer = JSONTransformer()
        
        # Create the Gradio interface
        self.interface = self._create_interface()
    
    def _create_interface(self) -> gr.Blocks:
        """
        Create the main Gradio interface with all tabs
        """
        with gr.Blocks(
            title="JSON Refiner Advanced Edition",
            theme=gr.themes.Soft(
                primary_hue="blue",
                secondary_hue="indigo",
                neutral_hue="slate"
            ),
            css=self._get_custom_css()
        ) as demo:
            
            gr.Markdown("""
            # 🚀 JSON Refiner Advanced Edition
            ### Professional JSON Processing Tool with Intelligent Transformation
            """)
            
            with gr.Tabs():
                # Tab 1: Core Refining
                with gr.TabItem("🔧 Core Refining"):
                    self._create_core_refining_tab()
                
                # Tab 2: Validation
                with gr.TabItem("✅ Validation"):
                    self._create_validation_tab()
                
                # Tab 3: Case Conversion
                with gr.TabItem("🔄 Case Conversion"):
                    self._create_case_conversion_tab()
                
                # Tab 4: Merge JSON
                with gr.TabItem("📦 Merge JSON"):
                    self._create_merge_tab()
                
                # Tab 5: Flatten/Unflatten
                with gr.TabItem("📊 Flatten/Unflatten"):
                    self._create_flatten_tab()
                
                # Tab 6: History
                with gr.TabItem("📜 History"):
                    self._create_history_tab()
                
                # Tab 7: Guide
                with gr.TabItem("📖 Guide"):
                    self._create_guide_tab()
            
            gr.Markdown("""
            ---
            ### 📊 System Status
            """)
            
            with gr.Row():
                with gr.Column(scale=1):
                    status_indicator = gr.HTML("""
                    <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                                padding: 10px; border-radius: 8px; color: white; text-align: center;">
                        ✅ System Online | Ready for Processing
                    </div>
                    """)
            
            return demo
    
    def _get_custom_css(self) -> str:
        """Return custom CSS for professional styling"""
        return """
        <style>
            .gradio-container {
                background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
            }
            .output-json {
                background: #1e1e1e;
                color: #d4d4d4;
                padding: 15px;
                border-radius: 8px;
                font-family: 'Courier New', monospace;
                border: 1px solid #333;
            }
            .success-message {
                background: linear-gradient(135deg, #84fab0 0%, #8fd3f4 100%);
                padding: 10px;
                border-radius: 8px;
                color: #1a1a1a;
                font-weight: bold;
            }
            .error-message {
                background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
                padding: 10px;
                border-radius: 8px;
                color: white;
                font-weight: bold;
            }
            .stat-box {
                background: rgba(255,255,255,0.9);
                padding: 10px;
                border-radius: 8px;
                box-shadow: 0 4px 6px rgba(0,0,0,0.1);
                margin: 5px;
            }
        </style>
        """
    
    def _create_core_refining_tab(self):
        """Create the core refining tab"""
        with gr.Row():
            with gr.Column(scale=1):
                input_text = gr.Textbox(
                    label="📝 Key-Value Pairs Input",
                    placeholder="Enter key-value pairs (one per line)\nExamples:\nname: John Doe\nage: 28\nactive: true\nscore: 95.5\naddress: {'city': 'NYC', 'zip': 10001}",
                    lines=10
                )
                
                with gr.Row():
                    case_style = gr.Radio(
                        choices=[style.value for style in CaseStyle],
                        label="🎯 Case Conversion Style",
                        value="snake_case"
                    )
                
                with gr.Row():
                    remove_nulls = gr.Checkbox(label="🗑️ Remove Null/Empty Values", value=False)
                    flatten_output = gr.Checkbox(label="📉 Flatten Nested Structure", value=False)
                
                process_btn = gr.Button("🔄 Process JSON", variant="primary", size="lg")
            
            with gr.Column(scale=1):
                output_json = gr.JSON(label="📋 Processed JSON Output")
                output_status = gr.HTML(label="📊 Status")
                output_stats = gr.JSON(label="📈 Statistics")
        
        def process_input(text, case_style_val, remove_nulls_flag, flatten_flag):
            try:
                # Parse key-value pairs
                data = self.type_inference.parse_key_value_pairs(text)
                
                if not data:
                    return (
                        {}, 
                        '<div class="error-message">❌ No valid key-value pairs found</div>',
                        {"error": "No data to process"}
                    )
                
                # Apply case conversion
                case_style_enum = next(style for style in CaseStyle if style.value == case_style_val)
                converted_data = self.case_converter.convert_keys(data, case_style_enum)
                
                # Apply transformations
                if remove_nulls_flag:
                    converted_data = self.transformer.remove_nulls(converted_data)
                
                if flatten_flag:
                    converted_data = self.transformer.flatten_json(converted_data)
                
                # Generate statistics
                stats = self.transformer.get_statistics(converted_data)
                
                # Log operation
                self.core._log_operation(
                    "core_refining",
                    data,
                    converted_data,
                    "success"
                )
                
                status_html = f"""
                <div class="success-message">
                    ✅ Successfully processed {len(data)} key-value pairs<br>
                    • Case Style: {case_style_val}<br>
                    • Remove Nulls: {'Yes' if remove_nulls_flag else 'No'}<br>
                    • Flatten: {'Yes' if flatten_flag else 'No'}
                </div>
                """
                
                return converted_data, status_html, stats
                
            except Exception as e:
                error_msg = str(e)
                self.core._log_operation(
                    "core_refining",
                    text,
                    None,
                    "failed",
                    error_msg
                )
                return (
                    {}, 
                    f'<div class="error-message">❌ Error: {error_msg}</div>',
                    {"error": error_msg}
                )
        
        process_btn.click(
            fn=process_input,
            inputs=[input_text, case_style, remove_nulls, flatten_output],
            outputs=[output_json, output_status, output_stats]
        )
    
    def _create_validation_tab(self):
        """Create the validation tab"""
        with gr.Row():
            with gr.Column():
                json_input = gr.Textbox(
                    label="📦 JSON Input",
                    placeholder='{"name": "John", "age": 28, "email": "john@example.com"}',
                    lines=5
                )
                
                schema_input = gr.Textbox(
                    label="📐 JSON Schema (optional)",
                    placeholder='{\n  "type": "object",\n  "properties": {\n    "name": {"type": "string"},\n    "age": {"type": "number"}\n  },\n  "required": ["name", "age"]\n}',
                    lines=8
                )
                
                required_fields = gr.Textbox(
                    label="⚠️ Required Fields (comma-separated)",
                    placeholder="name, age, email",
                    value=""
                )
                
                validate_btn = gr.Button("✅ Validate JSON", variant="primary")
            
            with gr.Column():
                validation_result = gr.HTML(label="📊 Validation Results")
                formatted_json = gr.JSON(label="📋 Parsed JSON")
        
        def validate_json(json_str, schema_str, required_str):
            try:
                # Parse JSON
                is_valid, data, message = self.validator.validate_json_string(json_str)
                
                if not is_valid:
                    return f'<div class="error-message">{message}</div>', {}
                
                results = [f"<div class='success-message'>✅ JSON Syntax Valid</div>"]
                
                # Check required fields
                if required_str:
                    req_valid, req_messages = self.validator.check_required_fields(data, required_str)
                    results.extend([f"<div>{msg}</div>" for msg in req_messages])
                
                # Validate against schema
                if schema_str.strip():
                    try:
                        schema = json5.loads(schema_str)
                        schema_valid, schema_messages = self.validator.validate_schema(data, schema)
                        results.extend([f"<div>{msg}</div>" for msg in schema_messages])
                    except Exception as e:
                        results.append(f"<div class='error-message'>❌ Invalid schema format: {str(e)}</div>")
                
                # Log operation
                self.core._log_operation(
                    "validation",
                    json_str,
                    data,
                    "success"
                )
                
                return "<br>".join(results), data
                
            except Exception as e:
                return f'<div class="error-message">❌ Error: {str(e)}</div>', {}
        
        validate_btn.click(
            fn=validate_json,
            inputs=[json_input, schema_input, required_fields],
            outputs=[validation_result, formatted_json]
        )
    
    def _create_case_conversion_tab(self):
        """Create the case conversion tab"""
        with gr.Row():
            with gr.Column():
                json_input = gr.Textbox(
                    label="📦 JSON Input",
                    placeholder='{"user_name": "John Doe", "user_age": 28, "is_active": true}',
                    lines=8
                )
                
                with gr.Row():
                    from_case = gr.Radio(
                        choices=["Detect Automatically"] + [style.value for style in CaseStyle],
                        label="🔤 From Case Style",
                        value="Detect Automatically"
                    )
                    
                    to_case = gr.Radio(
                        choices=[style.value for style in CaseStyle],
                        label="🎯 To Case Style",
                        value="camelCase"
                    )
                
                convert_btn = gr.Button("🔄 Convert Case", variant="primary")
            
            with gr.Column():
                converted_output = gr.JSON(label="📋 Converted JSON")
                conversion_stats = gr.JSON(label="📊 Conversion Statistics")
        
        def convert_case(json_str, from_style, to_style):
            try:
                # Parse JSON
                data = json5.loads(json_str)
                
                # Convert case
                to_case_enum = next(style for style in CaseStyle if style.value == to_style)
                converted = self.case_converter.convert_keys(data, to_case_enum)
                
                # Calculate stats
                original_keys = self._count_keys(data)
                converted_keys = self._count_keys(converted)
                
                stats = {
                    "original_keys": original_keys,
                    "converted_keys": converted_keys,
                    "keys_changed": converted_keys,
                    "conversion_style": to_style
                }
                
                # Log operation
                self.core._log_operation(
                    f"case_conversion_to_{to_style}",
                    data,
                    converted,
                    "success"
                )
                
                return converted, stats
                
            except Exception as e:
                return {"error": str(e)}, {"error": str(e)}
        
        convert_btn.click(
            fn=convert_case,
            inputs=[json_input, from_case, to_case],
            outputs=[converted_output, conversion_stats]
        )
    
    def _count_keys(self, obj):
        """Count total keys in nested object"""
        count = 0
        if isinstance(obj, dict):
            count += len(obj)
            for value in obj.values():
                count += self._count_keys(value)
        elif isinstance(obj, list):
            for item in obj:
                count += self._count_keys(item)
        return count
    
    def _create_merge_tab(self):
        """Create the merge JSON tab"""
        with gr.Row():
            with gr.Column():
                json1 = gr.Textbox(
                    label="📦 JSON Object 1",
                    placeholder='{"name": "John", "age": 28}',
                    lines=4
                )
                
                json2 = gr.Textbox(
                    label="📦 JSON Object 2",
                    placeholder='{"email": "john@example.com", "city": "New York"}',
                    lines=4
                )
                
                json3 = gr.Textbox(
                    label="📦 JSON Object 3 (optional)",
                    placeholder='{"active": true, "score": 95.5}',
                    lines=4
                )
                
                merge_btn = gr.Button("🔄 Merge JSON Objects", variant="primary")
            
            with gr.Column():
                merged_output = gr.JSON(label="📋 Merged Result")
                merge_details = gr.HTML(label="📊 Merge Details")
        
        def merge_objects(obj1_str, obj2_str, obj3_str):
            try:
                objects = []
                sources = []
                
                # Parse each non-empty JSON
                if obj1_str.strip():
                    obj1 = json5.loads(obj1_str)
                    objects.append(obj1)
                    sources.append("Object 1")
                
                if obj2_str.strip():
                    obj2 = json5.loads(obj2_str)
                    objects.append(obj2)
                    sources.append("Object 2")
                
                if obj3_str.strip():
                    obj3 = json5.loads(obj3_str)
                    objects.append(obj3)
                    sources.append("Object 3")
                
                if not objects:
                    return {}, "<div class='error-message'>❌ No valid JSON objects provided</div>"
                
                # Merge objects
                merged = self.transformer.merge_objects(*objects)
                
                # Log operation
                self.core._log_operation(
                    "merge",
                    objects,
                    merged,
                    "success"
                )
                
                # Create details HTML
                details = f"""
                <div class="success-message">
                    ✅ Successfully merged {len(objects)} objects<br>
                    • Sources: {', '.join(sources)}<br>
                    • Original keys: {sum(len(obj) for obj in objects)}<br>
                    • Merged keys: {len(merged)}<br>
                    • Conflicts resolved: Later objects override earlier ones
                </div>
                """
                
                return merged, details
                
            except Exception as e:
                return {"error": str(e)}, f"<div class='error-message'>❌ Error: {str(e)}</div>"
        
        merge_btn.click(
            fn=merge_objects,
            inputs=[json1, json2, json3],
            outputs=[merged_output, merge_details]
        )
    
    def _create_flatten_tab(self):
        """Create the flatten/unflatten tab"""
        with gr.Row():
            with gr.Column():
                json_input = gr.Textbox(
                    label="📦 JSON Input",
                    placeholder='{"user": {"name": "John", "profile": {"age": 28, "city": "NYC"}}, "scores": [95, 87, 92]}',
                    lines=8
                )
                
                with gr.Row():
                    operation = gr.Radio(
                        choices=["Flatten", "Unflatten"],
                        label="🔄 Operation",
                        value="Flatten"
                    )
                    
                    separator = gr.Textbox(
                        label="🔤 Separator",
                        value=".",
                        max_lines=1
                    )
                
                transform_btn = gr.Button("🔄 Transform", variant="primary")
            
            with gr.Column():
                transformed_output = gr.JSON(label="📋 Transformed JSON")
                transform_details = gr.HTML(label="📊 Transformation Details")
        
        def transform_flatten(json_str, op, sep):
            try:
                data = json5.loads(json_str)
                
                if op == "Flatten":
                    result = self.transformer.flatten_json(data, sep=sep)
                    op_name = "flatten"
                    details = f"✅ Flattened nested structure using '{sep}' separator"
                else:
                    result = self.transformer.unflatten_json(data, sep=sep)
                    op_name = "unflatten"
                    details = f"✅ Unflattened dot notation using '{sep}' separator"
                
                # Log operation
                self.core._log_operation(
                    op_name,
                    data,
                    result,
                    "success"
                )
                
                # Calculate stats
                if op == "Flatten":
                    original_depth = self.transformer.get_statistics(data)["depth"]
                    new_depth = self.transformer.get_statistics(result)["depth"]
                    depth_change = f"Depth reduced from {original_depth} to {new_depth}"
                else:
                    original_keys = len(data)
                    new_depth = self.transformer.get_statistics(result)["depth"]
                    depth_change = f"Restored nested structure, depth: {new_depth}"
                
                details_html = f"""
                <div class="success-message">
                    {details}<br>
                    {depth_change}<br>
                    • Keys in result: {len(result) if isinstance(result, dict) else 'N/A'}
                </div>
                """
                
                return result, details_html
                
            except Exception as e:
                return {"error": str(e)}, f"<div class='error-message'>❌ Error: {str(e)}</div>"
        
        transform_btn.click(
            fn=transform_flatten,
            inputs=[json_input, operation, separator],
            outputs=[transformed_output, transform_details]
        )
    
    def _create_history_tab(self):
        """Create the history tab with PDF download option"""
        with gr.Row():
            with gr.Column():
                refresh_btn = gr.Button("🔄 Refresh History", variant="secondary")
                clear_btn = gr.Button("🗑️ Clear History", variant="stop")
                
            with gr.Column():
                history_stats = gr.JSON(label="📊 Session Statistics")
        
        with gr.Row():
            with gr.Column():
                export_json_btn = gr.Button("📥 Export as JSON", variant="primary")
                export_pdf_btn = gr.Button("📄 Export as PDF", variant="primary")
                export_csv_btn = gr.Button("📊 Export as CSV", variant="primary")
        
        history_display = gr.Dataframe(
            headers=["Timestamp", "Operation", "Status", "Error"],
            label="📜 Transformation History",
            interactive=False,
            wrap=True
        )
        
        def get_history_data():
            history = self.core.get_history()
            stats = self.core.stats
            
            # Format for display
            display_data = []
            for record in history[-50:]:  # Show last 50 records
                display_data.append([
                    record.get("timestamp", "N/A")[11:19] if len(record.get("timestamp", "N/A")) > 11 else record.get("timestamp", "N/A"),
                    record.get("operation", "N/A"),
                    record.get("status", "N/A"),
                    (record.get("error_message", "")[:50] + "...") if record.get("error_message") and len(record.get("error_message")) > 50 else record.get("error_message", "")
                ])
            
            return display_data, stats
        
        def export_as_json():
            """Export history as JSON file"""
            history = self.core.get_history()
            return json.dumps(history, indent=2)
        
        def export_as_csv():
            """Export history as CSV file"""
            import csv
            from io import StringIO
            
            history = self.core.get_history()
            
            # Create CSV in memory
            output = StringIO()
            writer = csv.writer(output)
            
            # Write headers
            writer.writerow(["Timestamp", "Operation", "Status", "Error Message", "Input Data", "Output Data"])
            
            # Write data
            for record in history:
                writer.writerow([
                    record.get("timestamp", "N/A"),
                    record.get("operation", "N/A"),
                    record.get("status", "N/A"),
                    record.get("error_message", ""),
                    record.get("input_data", "")[:100] + "..." if len(record.get("input_data", "")) > 100 else record.get("input_data", ""),
                    record.get("output_data", "")[:100] + "..." if len(record.get("output_data", "")) > 100 else record.get("output_data", "")
                ])
            
            return output.getvalue()
        
        def export_as_pdf():
            """Export history as PDF file"""
            try:
                if not PDF_AVAILABLE:
                    return "PDF library not installed. Please install fpdf: pip install fpdf".encode()
                
                from fpdf import FPDF
                import tempfile
                import os
                from datetime import datetime
                
                history = self.core.get_history()
                stats = self.core.stats
                
                # Create PDF object
                pdf = FPDF()
                pdf.add_page()
                
                # Add title
                pdf.set_font("Arial", "B", 16)
                pdf.cell(0, 10, "JSON Refiner Advanced - History Report", ln=True, align="C")
                pdf.ln(10)
                
                # Add timestamp
                pdf.set_font("Arial", "", 10)
                pdf.cell(0, 10, f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", ln=True)
                pdf.ln(5)
                
                # Add statistics
                pdf.set_font("Arial", "B", 12)
                pdf.cell(0, 10, "Session Statistics:", ln=True)
                pdf.set_font("Arial", "", 10)
                pdf.cell(0, 10, f"Total Processed: {stats.get('total_processed', 0)}", ln=True)
                pdf.cell(0, 10, f"Successful: {stats.get('successful', 0)}", ln=True)
                pdf.cell(0, 10, f"Failed: {stats.get('failed', 0)}", ln=True)
                
                # Operations breakdown
                if stats.get('operations'):
                    pdf.ln(5)
                    pdf.set_font("Arial", "B", 10)
                    pdf.cell(0, 10, "Operations Breakdown:", ln=True)
                    pdf.set_font("Arial", "", 10)
                    for op, count in stats['operations'].items():
                        pdf.cell(0, 10, f"  • {op}: {count}", ln=True)
                
                pdf.ln(10)
                
                # Add history records
                pdf.set_font("Arial", "B", 12)
                pdf.cell(0, 10, "Recent Transformations:", ln=True)
                pdf.ln(5)
                
                # Table headers
                pdf.set_font("Arial", "B", 9)
                pdf.set_fill_color(200, 220, 255)
                pdf.cell(30, 10, "Time", 1, 0, "C", 1)
                pdf.cell(40, 10, "Operation", 1, 0, "C", 1)
                pdf.cell(25, 10, "Status", 1, 0, "C", 1)
                pdf.cell(95, 10, "Error/Info", 1, 1, "C", 1)
                
                # Table data
                pdf.set_font("Arial", "", 8)
                for record in history[-20:]:  # Last 20 records
                    timestamp = record.get("timestamp", "N/A")[11:19] if len(record.get("timestamp", "N/A")) > 11 else record.get("timestamp", "N/A")
                    operation = record.get("operation", "N/A")[:15] + "..." if len(record.get("operation", "N/A")) > 15 else record.get("operation", "N/A")
                    status = record.get("status", "N/A")
                    error = record.get("error_message", "")[:40] + "..." if record.get("error_message") and len(record.get("error_message")) > 40 else record.get("error_message", "")
                    
                    # Set color based on status
                    if status == "success":
                        pdf.set_fill_color(200, 255, 200)  # Light green
                    else:
                        pdf.set_fill_color(255, 200, 200)  # Light red
                    
                    pdf.cell(30, 8, timestamp, 1, 0, "C", 1)
                    pdf.cell(40, 8, operation, 1, 0, "L", 1)
                    pdf.cell(25, 8, status, 1, 0, "C", 1)
                    pdf.cell(95, 8, error, 1, 1, "L", 1)
                
                # Add footer with summary
                pdf.ln(10)
                pdf.set_font("Arial", "I", 8)
                pdf.cell(0, 10, f"Total records: {len(history)} | Showing last 20 records", ln=True, align="C")
                
                # Save to temporary file
                temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.pdf')
                pdf.output(temp_file.name)
                
                # Read the file
                with open(temp_file.name, 'rb') as f:
                    pdf_bytes = f.read()
                
                # Clean up
                os.unlink(temp_file.name)
                
                return pdf_bytes
                
            except Exception as e:
                print(f"PDF generation error: {str(e)}")
                # Return error as bytes
                error_msg = f"PDF generation failed: {str(e)}"
                return error_msg.encode()
        
        refresh_btn.click(
            fn=get_history_data,
            inputs=[],
            outputs=[history_display, history_stats]
        )
        
        clear_btn.click(
            fn=self.core.clear_history,
            inputs=[],
            outputs=[history_stats]
        ).then(
            fn=lambda: ([], self.core.stats),
            inputs=[],
            outputs=[history_display, history_stats]
        )
        
        export_json_btn.click(
            fn=export_as_json,
            inputs=[],
            outputs=[gr.File(label="Download JSON History")]
        )
        
        export_csv_btn.click(
            fn=export_as_csv,
            inputs=[],
            outputs=[gr.File(label="Download CSV History")]
        )
        
        export_pdf_btn.click(
            fn=export_as_pdf,
            inputs=[],
            outputs=[gr.File(label="Download PDF History")]
        )
    
    def _create_guide_tab(self):
        """Create the user guide tab"""
        guide_text = '''
# 📖 JSON Refiner Advanced - User Guide

## 🎯 Overview
JSON Refiner Advanced is a professional JSON processing tool that helps you validate, transform, and refine JSON data with ease.

## 📝 Key Features

### 1. Core Refining
- **Input Format**: Key-value pairs (key: value, key=value, or key - value)
- **Automatic Type Inference**: Detects booleans, numbers, nulls, arrays, and objects
- **Case Conversion**: Supports snake_case, camelCase, kebab-case, and PascalCase
- **Null Removal**: Remove all null/None values
- **Flattening**: Convert nested structures to dot notation

### 2. Validation
- **JSON Syntax Check**: Validates JSON format
- **Required Fields**: Check for mandatory fields
- **Schema Validation**: Validate against JSON Schema (Draft 7)

### 3. Case Conversion
- Convert between different naming conventions
- Preserves nested structure
- Automatic detection of current case style

### 4. Merge JSON
- Deep merge multiple JSON objects
- Later objects override earlier ones
- Handles nested structures

### 5. Flatten/Unflatten
- Convert nested JSON to flat dot notation
- Restore flat notation to nested structure
- Customizable separator

### 6. History Tracking
- Automatic logging of all operations
- Export history as JSON, CSV, or PDF
- Session statistics

## 💡 Examples

### Example 1: Basic Key-Value Conversion
Input:
name: John Doe
age: 28
active: true
score: 95.5

Output (snake_case):
{
    "name": "John Doe",
    "age": 28,
    "active": true,
    "score": 95.5
}

### Example 2: Nested Structure
Input:
user.name: John
user.profile.age: 28
user.profile.city: NYC

Output (with flatten):
{
    "user.name": "John",
    "user.profile.age": 28,
    "user.profile.city": "NYC"
}

### Example 3: Type Inference
Input:
is_active: yes
count: 42
price: 19.99
tags: ["premium", "new"]
address: null

Output:
{
    "is_active": true,
    "count": 42,
    "price": 19.99,
    "tags": ["premium", "new"],
    "address": null
}

## ⚠️ Tips & Troubleshooting

### Best Practices
1. **Consistent Format**: Use the same separator for all key-value pairs
2. **Valid JSON**: Ensure arrays and objects use proper JSON syntax
3. **Field Names**: Avoid special characters in keys
4. **Required Fields**: Always specify required fields before validation

### Common Issues
- **Invalid JSON**: Check quotes and brackets
- **Type Inference**: Numbers with leading zeros become strings
- **Case Conversion**: Special characters are converted to underscores
- **Flattening**: Cannot unflatten if same key appears at different levels

### Performance Tips
- Process large JSON in chunks
- Use flattening for spreadsheet analysis
- Enable null removal for cleaner output
- Check history for debugging transformations

## 📊 Statistics Interpretation
- **Depth**: Maximum nesting level
- **Key Count**: Total number of keys
- **Array Count**: Number of arrays
- **Object Count**: Number of objects
- **Type Counts**: Distribution of value types

---
'''
        gr.Markdown(guide_text)
    
    def launch(self, share: bool = False, server_port: int = 7860):
        """Launch the Gradio interface"""
        self.interface.launch(
            share=share,
            server_port=server_port,
            server_name="0.0.0.0",
            debug=True
        )

# ============================================================================
# MILESTONE 5: Testing & Deployment
# ============================================================================

def run_tests():
    """Run comprehensive tests for all components"""
    print("=" * 60)
    print("Running JSON Refiner Advanced Tests")
    print("=" * 60)
    
    tests_passed = 0
    tests_failed = 0
    
    # Test 1: Type Inference
    print("\n📊 Test 1: Type Inference System")
    try:
        assert TypeInferenceSystem.infer_type("true") is True
        assert TypeInferenceSystem.infer_type("false") is False
        assert TypeInferenceSystem.infer_type("42") == 42
        assert TypeInferenceSystem.infer_type("3.14") == 3.14
        assert TypeInferenceSystem.infer_type("null") is None
        assert TypeInferenceSystem.infer_type("[1,2,3]") == [1,2,3]
        print("  ✅ Type inference tests passed")
        tests_passed += 1
    except Exception as e:
        print(f"  ❌ Type inference test failed: {e}")
        tests_failed += 1
    
    # Test 2: Case Conversion
    print("\n🔄 Test 2: Case Conversion")
    try:
        assert CaseConverter.to_snake_case("userName") == "user_name"
        assert CaseConverter.to_camel_case("user_name") == "userName"
        assert CaseConverter.to_kebab_case("userName") == "user-name"
        assert CaseConverter.to_pascal_case("user_name") == "UserName"
        print("  ✅ Case conversion tests passed")
        tests_passed += 1
    except Exception as e:
        print(f"  ❌ Case conversion test failed: {e}")
        tests_failed += 1
    
    # Test 3: Flatten/Unflatten
    print("\n📉 Test 3: Flatten/Unflatten")
    try:
        nested = {"user": {"name": "John", "profile": {"age": 28}}}
        flat = JSONTransformer.flatten_json(nested)
        assert flat == {"user.name": "John", "user.profile.age": 28}
        unflat = JSONTransformer.unflatten_json(flat)
        assert unflat == nested
        print("  ✅ Flatten/unflatten tests passed")
        tests_passed += 1
    except Exception as e:
        print(f"  ❌ Flatten/unflatten test failed: {e}")
        tests_failed += 1
    
    # Test 4: Merge Objects
    print("\n📦 Test 4: Merge Objects")
    try:
        obj1 = {"a": 1, "b": {"c": 2}}
        obj2 = {"b": {"d": 3}, "e": 4}
        merged = JSONTransformer.merge_objects(obj1, obj2)
        assert merged == {"a": 1, "b": {"c": 2, "d": 3}, "e": 4}
        print("  ✅ Merge tests passed")
        tests_passed += 1
    except Exception as e:
        print(f"  ❌ Merge test failed: {e}")
        tests_failed += 1
    
    # Test 5: Key-Value Parsing
    print("\n📝 Test 5: Key-Value Parsing")
    try:
        text = "name: John\nage: 28\nactive: true"
        parsed = TypeInferenceSystem.parse_key_value_pairs(text)
        assert parsed == {"name": "John", "age": 28, "active": True}
        print("  ✅ Key-value parsing tests passed")
        tests_passed += 1
    except Exception as e:
        print(f"  ❌ Key-value parsing test failed: {e}")
        tests_failed += 1
    
    # Summary
    print("\n" + "=" * 60)
    print(f"Test Summary: {tests_passed} passed, {tests_failed} failed")
    print("=" * 60)
    
    return tests_failed == 0

# Google Colab specific launch function
def launch_colab():
    """Launch function specifically for Google Colab"""
    print("""
    ╔══════════════════════════════════════════════════════════╗
    ║     JSON Refiner Advanced Edition - Google Colab        ║
    ║              Professional JSON Processing               ║
    ║                                                          ║
    ║          Features:                                       ║
    ║          • PDF Export Available                         ║
    ║          • CSV Export Available                         ║
    ║          • JSON Export Available                        ║
    ╚══════════════════════════════════════════════════════════╝
    """)
    
    if not PDF_AVAILABLE:
        print("⚠️  PDF export is not available. Install fpdf for PDF support:")
        print("    !pip install fpdf")
    
    app = JSONRefinerApp()
    app.launch(share=True)

# Main execution
if __name__ == "__main__":
    launch_colab()