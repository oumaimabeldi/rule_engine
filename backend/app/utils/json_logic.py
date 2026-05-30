import inspect
import sys
from functools import reduce

import json_logic as _json_logic_module

# c'est une foction patch pour rendre la lib json-logic compatible avec Python 3, en corrigeant les vérifications de type et l'accès aux clés du dict.
def _patch_json_logic_py3() -> None:
    if getattr(_json_logic_module, "_py3_patched", False):
        return

    source = inspect.getsource(_json_logic_module.jsonLogic)
    source = source.replace("type(tests) != dict", "not isinstance(tests, dict)")
    source = source.replace("tests.keys()[0]", "list(tests.keys())[0]")

    namespace = dict(_json_logic_module.__dict__)
    namespace.setdefault("reduce", reduce)
    namespace.setdefault("sys", sys)
    exec(source, namespace)
    _json_logic_module.jsonLogic = namespace["jsonLogic"]
    _json_logic_module._py3_patched = True


_patch_json_logic_py3()


def execute_rule(logic:dict, data:dict) -> any:
    try:
        return _json_logic_module.jsonLogic(logic, data)
    except Exception as e:
        raise ValueError(f"Rule execution error : {str(e)}")

    
  