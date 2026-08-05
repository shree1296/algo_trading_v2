from __future__ import annotations

import inspect
import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from backend_v2.core.dependencies import get_scanner_manager
from . import scanner_mapper

logger = logging.getLogger(__name__)

router = APIRouter()


def _invoke_scanner_method(scanner_manager: Any, method_name: str, *args: Any, **kwargs: Any) -> Any:
    """Invoke a method on the scanner manager, adapting to its signature.

    If the method expects no arguments, call it without any.
    If it expects one argument, call it with the first positional argument (if provided) or None.
    Otherwise, call it with the given arguments.
    """
    method = getattr(scanner_manager, method_name, None)
    if not callable(method):
        raise AttributeError(f"Scanner manager does not provide {method_name}")

    sig = inspect.signature(method)
    param_count = len(sig.parameters)

    # If the method expects exactly zero parameters, call it with no arguments.
    if param_count == 0:
        return method()

    # If the method expects exactly one parameter, try to call it with a single argument.
    if param_count == 1:
        # Use the first positional argument if provided, otherwise None.
        if args:
            return method(args[0])
        # If the first parameter has a default, we can call with no args.
        first_param = next(iter(sig.parameters.values()))
        if first_param.default != inspect.Parameter.empty:
            return method()
        return method(None)

    # Otherwise, call with the given arguments and keyword arguments.
    return method(*args, **kwargs)


@router.post("/scanner/start")
def scanner_start(scanner_manager: Any = Depends(get_scanner_manager)) -> dict[str, Any]:
    try:
        return scanner_mapper.map_scanner_status(_invoke_scanner_method(scanner_manager, "start"))
    except Exception as exc:
        logger.exception("Scanner start failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/scanner/stop")
def scanner_stop(scanner_manager: Any = Depends(get_scanner_manager)) -> dict[str, Any]:
    try:
        return scanner_mapper.map_scanner_status(_invoke_scanner_method(scanner_manager, "stop"))
    except Exception as exc:
        logger.exception("Scanner stop failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/scanner/status")
def scanner_status(scanner_manager: Any = Depends(get_scanner_manager)) -> dict[str, Any]:
    try:
        return scanner_mapper.map_scanner_status(scanner_manager.get_status())
    except Exception:
        logger.exception("Scanner status endpoint failed, returning fallback")
        return scanner_mapper.map_scanner_status({"running": False, "status": "UNAVAILABLE"})


@router.get("/scanner/history")
def scanner_history(scanner_manager: Any = Depends(get_scanner_manager)) -> dict[str, Any]:
    try:
        return scanner_mapper.map_scanner_history(scanner_manager.get_history())
    except Exception as exc:
        logger.exception("Scanner history endpoint failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/scanner/results")
def scanner_results(scanner_manager: Any = Depends(get_scanner_manager)) -> dict[str, Any]:
    try:
        return scanner_mapper.map_scanner_results(scanner_manager.get_results())
    except Exception as exc:
        logger.exception("Scanner results endpoint failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/scanner/candidates")
def scanner_candidates(scanner_manager: Any = Depends(get_scanner_manager)) -> dict[str, Any]:
    try:
        logger.debug("Scanner endpoint manager id=%s", id(scanner_manager))
        return scanner_mapper.map_scanner_candidates(scanner_manager.get_candidates())
    except Exception as exc:
        logger.exception("Scanner candidates endpoint failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/scanner/config")
def scanner_config(scanner_manager: Any = Depends(get_scanner_manager)) -> dict[str, Any]:
    try:
        return scanner_mapper.map_scanner_config(scanner_manager.get_config())
    except Exception as exc:
        logger.exception("Scanner config endpoint failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/scanner/runtime")
def scanner_runtime(scanner_manager: Any = Depends(get_scanner_manager)) -> dict[str, Any]:
    try:
        return scanner_mapper.map_scanner_runtime(scanner_manager.get_runtime())
    except Exception as exc:
        logger.exception("Scanner runtime endpoint failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc