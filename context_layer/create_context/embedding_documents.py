def get_method_doc(item, service, normalize_path, call_list):
    def extract_action_description(method_name):
        name = method_name.lower()
        if name.startswith("create"):
            return "create a new entity"
        elif name.startswith("get") or name.startswith("fetch"):
            return "retrieve or read an entity"
        elif name.startswith("update"):
            return "update an existing entity"
        elif name.startswith("delete") or name.startswith("remove"):
            return "delete an entity"
        elif name.startswith("save"):
            return "persist data"
        return f"perform operation: {method_name}"


    action_desc = extract_action_description(item['method'])

    doc = f"""
    [TYPE] Method

    This is a {item.get('layer','')} layer method in a Spring Boot microservice.

    [SERVICE CONTEXT]
    Service: {service}
    Layer: {item.get('layer','')}

    [CODE IDENTITY]
    Class: {item['class']}
    Method: {item['method']}
    Return Type: {item.get('returnType','')}

    [FUNCTIONAL DESCRIPTION]
    This method is responsible for: {action_desc}.
    It likely handles business logic related to this operation.

    [DATA INTERACTION]
    Reads: {', '.join(item.get('reads', [])) or 'None'}
    Writes: {', '.join(item.get('writes', [])) or 'None'}

    [DEPENDENCIES / CALL FLOW]
    Calls: {', '.join(call_list) or 'None'}

    [ANNOTATIONS]
    Annotations: {', '.join(item.get('annotations', [])) or 'None'}

    [PARAMETERS]
    Parameters: {', '.join(item.get('parameters', [])) if item.get('parameters') else 'None'}

    [FILE CONTEXT]
    File: {normalize_path(item['file'])}

    [KEYWORDS]
    {item['method']} {item['class']} {service} {item.get('layer','')}
    """
    return doc

def get_class_doc(item, service, normalize_path, field_list, injection_list):
    doc = f"""
    [TYPE] Class

    This is a class in a Spring Boot microservice.

    [SERVICE CONTEXT]
    Service: {service}
    Layer: {item.get('layer','')}

    [CLASS IDENTITY]
    Class: {item['class']}

    [RESPONSIBILITY]
    This class is responsible for handling operations in the {item.get('layer','')} layer.

    [STRUCTURE]
    Fields: {', '.join(field_list) or 'None'}

    [DEPENDENCIES]
    Injected Dependencies: {', '.join(injection_list) or 'None'}

    [BEHAVIOR]
    Methods: {', '.join(item.get('methods', [])) or 'None'}

    [FILE CONTEXT]
    File: {normalize_path(item['file'])}

    [KEYWORDS]
    {item['class']} {service} {item.get('layer','')}
    """
    return doc

def get_repository_doc(item, service, normalize_path):
    doc = f"""
    [TYPE] Repository

    This is a Spring Data repository used for database operations.

    [SERVICE CONTEXT]
    Service: {service}

    [REPOSITORY IDENTITY]
    Repository: {item['class']}
    Model: {item.get('model','')}

    [RESPONSIBILITY]
    This repository handles persistence and database interaction for the model.

    [FILE CONTEXT]
    File: {normalize_path(item['file'])}

    [KEYWORDS]
    {item['class']} {item.get('model','')} repository database persistence
    """
    return doc

def get_model_doc(item, service, normalize_path):
    doc = f"""
    [TYPE] Model

    This is a JPA entity representing a database table.

    [SERVICE CONTEXT]
    Service: {service}

    [MODEL IDENTITY]
    Model Class: {item['id']}

    [RESPONSIBILITY]
    This model defines the structure of data stored in the database.

    [FILE CONTEXT]
    File: {normalize_path(item['file'])}

    [KEYWORDS]
    {item['id']} entity model database table
    """
    return doc