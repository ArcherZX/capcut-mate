import yaml
import sys
import json
from fastapi.openapi.utils import get_openapi
from main import app
from src.router.v1 import router as v1_router

import copy

def resolve_refs(schema, components, depth=0):
    if depth > 10:  # Avoid infinite recursion
        return schema
        
    if not isinstance(schema, dict):
        return schema
        
    # Handle $ref
    if "$ref" in schema:
        ref = schema["$ref"]
        if ref.startswith("#/components/schemas/"):
            name = ref.split("/")[-1]
            if "schemas" in components and name in components["schemas"]:
                # Resolve the referenced schema
                referenced = components["schemas"][name]
                # Recursively resolve
                resolved = resolve_refs(referenced, components, depth + 1)
                return resolved
                
    # Handle allOf - attempt to flatten if it's object composition
    if "allOf" in schema:
        merged = {}
        properties = {}
        required = set()
        
        # Helper to merge into our flattened structure
        def merge_schema(s):
            if "properties" in s:
                properties.update(s["properties"])
            if "required" in s:
                required.update(s["required"])
            if "type" in s and s["type"] != "object":
                # If one of the allOf items is not object (e.g. primitive), we might have issues flattening
                pass
        
        # Resolve each item in allOf
        resolved_items = [resolve_refs(item, components, depth + 1) for item in schema["allOf"]]
        
        # If all items look like objects or partials, merge them
        is_mergeable = True
        for item in resolved_items:
            # It's mergeable if it has properties or is type object (or no type but has props)
            if "properties" in item or item.get("type") == "object":
                continue
            # Also allow simple constraints without type
            if set(item.keys()).issubset({"type", "description", "title", "default", "example"}):
                continue
            is_mergeable = False
            
        if is_mergeable:
            new_schema = {"type": "object"}
            for item in resolved_items:
                if "properties" in item:
                    if "properties" not in new_schema:
                        new_schema["properties"] = {}
                    new_schema["properties"].update(item["properties"])
                if "required" in item:
                    if "required" not in new_schema:
                        new_schema["required"] = []
                    # Add unique required fields
                    current_req = set(new_schema["required"])
                    for r in item["required"]:
                        if r not in current_req:
                            new_schema["required"].append(r)
                # Merge other fields like description? Last write wins or concat?
                # Usually specific schema overrides generic.
                for k, v in item.items():
                    if k not in ["properties", "required", "allOf", "$ref"]:
                        new_schema[k] = v
            return new_schema

    # Recursive traversal for containers
    new_schema = schema.copy()
    if "properties" in new_schema:
        for k, v in new_schema["properties"].items():
            new_schema["properties"][k] = resolve_refs(v, components, depth)
    if "items" in new_schema:
        new_schema["items"] = resolve_refs(new_schema["items"], components, depth)
    if "additionalProperties" in new_schema and isinstance(new_schema["additionalProperties"], dict):
        new_schema["additionalProperties"] = resolve_refs(new_schema["additionalProperties"], components, depth)
    for k in ["oneOf", "anyOf"]:
        if k in new_schema:
            new_schema[k] = [resolve_refs(i, components, depth) for i in new_schema[k]]
            
    return new_schema

def generate_strict_openapi():
    # 1. Load the reference yaml to get the structure and manual examples
    try:
        with open("openapi copy.yaml", "r", encoding="utf-8") as f:
            reference_yaml = yaml.safe_load(f)
    except FileNotFoundError:
        print("Error: openapi copy.yaml not found.")
        return

    paths = {}
    
    # Get the auto-generated schema to reuse Pydantic schemas
    generated_schema = get_openapi(
        title=reference_yaml.get("info", {}).get("title", app.title),
        version=reference_yaml.get("info", {}).get("version", app.version),
        openapi_version="3.0.1",
        description=reference_yaml.get("info", {}).get("description", app.description),
        routes=app.routes,
    )
    
    components = generated_schema.get("components", {})
    
    # 3. Build paths dictionary
    # Start with reference paths to preserve order and content
    paths = reference_yaml.get("paths", {})
    print(f"Loaded {len(paths)} paths from reference.")
    # print(f"Reference paths: {list(paths.keys())}")
    
    # Filter responses for existing paths (keep only '200')
    for path_key, path_item in paths.items():
        for method, operation in path_item.items():
            if method in ['get', 'post', 'put', 'delete', 'patch']:
                if "responses" in operation:
                    # Filter to keep only '200'
                    new_responses = {}
                    if "200" in operation["responses"]:
                        new_responses["200"] = operation["responses"]["200"]
                    elif 200 in operation["responses"]:
                        new_responses["200"] = operation["responses"][200]
                    elif "200" in operation["responses"]: # String key
                         new_responses["200"] = operation["responses"]["200"]
                    
                    operation["responses"] = new_responses

    # Iterate over v1_router routes to add missing ones
    for route in v1_router.routes:
        path = route.path
        methods = route.methods
        
        for method in methods:
            if method.lower() not in ['post', 'get']:
                continue
                
            op_id = route.name
            
            # Check matching by path name (preferred) or operationId
            # openapi copy.yaml uses paths like /create_draft
            # route.path is /create_draft
            
            # We try to match by route.path first
            path_key = route.path
            
            # If path already exists in reference, skip it to preserve original
            if path_key in paths:
                # print(f"Skipping {path_key} as it exists in reference")
                continue
            
            # Fallback: check if /{op_id} exists
            if f"/{op_id}" in paths:
                # print(f"Skipping /{op_id} as it exists in reference")
                continue
                
            path_key = f"/{op_id}"
            print(f"Adding new path: {path_key} (op_id: {op_id})")
            
            # Find the corresponding path in generated schema
            found_generated_path = None
            for gen_path, gen_methods in generated_schema["paths"].items():
                if gen_path.endswith(f"/{op_id}"):
                    found_generated_path = gen_path
                    break
            
            if not found_generated_path:
                print(f"Warning: Could not find generated path for {op_id}")
                continue
                
            gen_operation = generated_schema["paths"][found_generated_path][method.lower()]
            
            new_operation = {
                "operationId": op_id,
                "summary": gen_operation.get("summary", ""),
            }
            
            # Resolve requestBody schemas inline
            if "requestBody" in gen_operation:
                rb = copy.deepcopy(gen_operation["requestBody"])
                if "content" in rb:
                    for media_type, media_content in rb["content"].items():
                        if "schema" in media_content:
                            media_content["schema"] = resolve_refs(media_content["schema"], components)
                new_operation["requestBody"] = rb
                
            # Resolve responses schemas inline
            if "responses" in gen_operation:
                resps = copy.deepcopy(gen_operation["responses"])
                new_resps = {}
                # Only keep 200
                if "200" in resps:
                    new_resps["200"] = resps["200"]
                elif 200 in resps:
                    new_resps["200"] = resps[200]
                
                for status_code, resp_obj in new_resps.items():
                    if "content" in resp_obj:
                        for media_type, media_content in resp_obj["content"].items():
                            if "schema" in media_content:
                                media_content["schema"] = resolve_refs(media_content["schema"], components)
                new_operation["responses"] = new_resps

            if path_key not in paths:
                paths[path_key] = {}
            paths[path_key][method.lower()] = new_operation

    # 4. Construct the final OpenAPI object
    # Use components from reference to support existing refs
    final_components = reference_yaml.get("components", {})
    
    # Order: components, info, openapi, paths (to match openapi copy.yaml)
    final_spec = {}
    
    # Add components first
    if final_components:
        final_spec["components"] = final_components
        
    # Add info
    final_spec["info"] = reference_yaml.get("info", {
        "title": "CapCut Mate API",
        "version": "v1",
        "description": "CapCut Mate API"
    })
    
    # Add openapi version
    final_spec["openapi"] = "3.0.1"
    
    # Add paths
    final_spec["paths"] = paths
    
    # 5. Merge manual examples from reference if they exist (already included in final_components)
    # But if we wanted to merge generated components (we don't need to as we inlined), we could.
    # We leave it as is.

    # 6. Post-process to fix 3.1 to 3.0 issues (nullable)
    final_spec = convert_schema_to_301(final_spec)

    # Custom Dumper for 4-space indent
    class IndentDumper(yaml.SafeDumper):
        def increase_indent(self, flow=False, indentless=False):
            return super(IndentDumper, self).increase_indent(flow, False)

        def ignore_aliases(self, data):
            return True

    # 7. Write to openapi.yaml
    with open("openapi.yaml", "w", encoding="utf-8") as f:
        yaml.dump(final_spec, f, Dumper=IndentDumper, allow_unicode=True, sort_keys=False, indent=4, default_flow_style=False, width=10000)
    
    print("Generated strict openapi.yaml successfully.")

def convert_schema_to_301(schema):
    if isinstance(schema, dict):
        # Handle anyOf with null -> nullable
        if "anyOf" in schema:
            any_of = schema["anyOf"]
            # Check for both None and "null"
            null_type = next((item for item in any_of if item.get("type") == "null" or item.get("type") is None), None)
            non_null_types = [item for item in any_of if item.get("type") != "null" and item.get("type") is not None]
            
            if null_type and len(non_null_types) == 1:
                real_schema = non_null_types[0]
                del schema["anyOf"]
                for k, v in real_schema.items():
                    schema[k] = convert_schema_to_301(v)
                schema["nullable"] = True
                # Skip further recursion for this object since we replaced it
                # But we need to recurse into the NEW properties we just added
                # The recursive call above schema[k] = ... handles it.
                return schema
            
        # Generic recursion for all values
        for k, v in schema.items():
            convert_schema_to_301(v)

    elif isinstance(schema, list):
        for item in schema:
            convert_schema_to_301(item)
            
    return schema

if __name__ == "__main__":
    generate_strict_openapi()
