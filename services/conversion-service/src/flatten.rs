use indexmap::IndexMap;
use serde_json::Value;

/// Flattens a JSON value into a flat key-value map with dotted notation
/// 
/// Examples:
/// - `{"a": 1, "b": {"c": 2}}` → `{"a": "1", "b.c": "2"}`
/// - `{"arr": [1, 2, 3]}` → `{"arr": "1|2|3"}`
/// - `{"arr": [{"x": 1}]}` → `{"arr": "[{\"x\":1}]"}`
pub fn flatten_json(value: &Value) -> IndexMap<String, String> {
    let mut result = IndexMap::new();
    flatten_recursive(value, String::new(), &mut result);
    result
}

fn flatten_recursive(value: &Value, prefix: String, result: &mut IndexMap<String, String>) {
    match value {
        Value::Null => {
            result.insert(prefix, String::new());
        }
        Value::Bool(b) => {
            result.insert(prefix, b.to_string());
        }
        Value::Number(n) => {
            result.insert(prefix, n.to_string());
        }
        Value::String(s) => {
            result.insert(prefix, s.clone());
        }
        Value::Array(arr) => {
            // Check if all elements are primitives
            let all_primitives = arr.iter().all(|v| {
                matches!(v, Value::Null | Value::Bool(_) | Value::Number(_) | Value::String(_))
            });

            if all_primitives {
                // Join primitives with "|"
                let joined = arr
                    .iter()
                    .map(|v| match v {
                        Value::Null => String::new(),
                        Value::Bool(b) => b.to_string(),
                        Value::Number(n) => n.to_string(),
                        Value::String(s) => s.clone(),
                        _ => unreachable!(),
                    })
                    .collect::<Vec<_>>()
                    .join("|");
                result.insert(prefix, joined);
            } else {
                // Serialize complex arrays as JSON string
                result.insert(prefix, serde_json::to_string(arr).unwrap_or_default());
            }
        }
        Value::Object(obj) => {
            if obj.is_empty() {
                result.insert(prefix, String::from("{}"));
            } else {
                for (key, val) in obj {
                    let new_prefix = if prefix.is_empty() {
                        key.clone()
                    } else {
                        format!("{}.{}", prefix, key)
                    };
                    flatten_recursive(val, new_prefix, result);
                }
            }
        }
    }
}

/// Extract array from JSON based on path (e.g., "logs", "metadata.events")
/// The returned reference has the same lifetime as the input value
pub fn extract_array<'a>(value: &'a Value, path: &str) -> Result<&'a Vec<Value>, String> {
    let mut current = value;
    
    for segment in path.split('.') {
        current = current
            .get(segment)
            .ok_or_else(|| format!("Path segment '{}' not found", segment))?;
    }
    
    current
        .as_array()
        .ok_or_else(|| format!("Path '{}' does not point to an array", path))
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn test_flatten_simple() {
        let json = json!({"a": 1, "b": "hello"});
        let flat = flatten_json(&json);
        
        assert_eq!(flat.get("a"), Some(&"1".to_string()));
        assert_eq!(flat.get("b"), Some(&"hello".to_string()));
    }

    #[test]
    fn test_flatten_nested() {
        let json = json!({"a": 1, "b": {"c": 2, "d": {"e": 3}}});
        let flat = flatten_json(&json);
        
        assert_eq!(flat.get("a"), Some(&"1".to_string()));
        assert_eq!(flat.get("b.c"), Some(&"2".to_string()));
        assert_eq!(flat.get("b.d.e"), Some(&"3".to_string()));
    }

    #[test]
    fn test_flatten_array_primitives() {
        let json = json!({"arr": [1, 2, 3]});
        let flat = flatten_json(&json);
        
        assert_eq!(flat.get("arr"), Some(&"1|2|3".to_string()));
    }

    #[test]
    fn test_flatten_array_objects() {
        let json = json!({"arr": [{"x": 1}, {"y": 2}]});
        let flat = flatten_json(&json);
        
        assert!(flat.get("arr").unwrap().contains("\"x\":1"));
    }

    #[test]
    fn test_flatten_null_values() {
        let json = json!({"a": null, "b": {"c": null}});
        let flat = flatten_json(&json);
        
        assert_eq!(flat.get("a"), Some(&String::new()));
        assert_eq!(flat.get("b.c"), Some(&String::new()));
    }

    #[test]
    fn test_flatten_empty_object() {
        let json = json!({"a": {}});
        let flat = flatten_json(&json);
        
        assert_eq!(flat.get("a"), Some(&"{}".to_string()));
    }

    #[test]
    fn test_flatten_mixed_array() {
        let json = json!({"arr": [1, "hello", null]});
        let flat = flatten_json(&json);
        
        assert_eq!(flat.get("arr"), Some(&"1|hello|".to_string()));
    }

    #[test]
    fn test_extract_array() {
        let json = json!({"logs": [{"a": 1}, {"b": 2}]});
        let arr = extract_array(&json, "logs").unwrap();
        
        assert_eq!(arr.len(), 2);
    }

    #[test]
    fn test_extract_nested_array() {
        let json = json!({"metadata": {"events": [{"a": 1}]}});
        let arr = extract_array(&json, "metadata.events").unwrap();
        
        assert_eq!(arr.len(), 1);
    }

    #[test]
    fn test_extract_array_not_found() {
        let json = json!({"logs": []});
        let result = extract_array(&json, "missing");
        
        assert!(result.is_err());
        assert!(result.unwrap_err().contains("Path segment 'missing' not found"));
    }

    #[test]
    fn test_extract_array_not_array() {
        let json = json!({"logs": {"a": 1}});
        let result = extract_array(&json, "logs");
        
        assert!(result.is_err());
        assert!(result.unwrap_err().contains("does not point to an array"));
    }

    #[test]
    fn test_extract_deep_nested_array() {
        let json = json!({
            "level1": {
                "level2": {
                    "level3": [1, 2, 3]
                }
            }
        });
        let arr = extract_array(&json, "level1.level2.level3").unwrap();
        
        assert_eq!(arr.len(), 3);
    }
}
