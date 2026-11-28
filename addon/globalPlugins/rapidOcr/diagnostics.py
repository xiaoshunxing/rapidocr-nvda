"""Diagnostics report (no recognized text is ever included)."""

from __future__ import annotations

import time

import addonHandler
import wx
from logHandler import log

from . import bootstrap, config_spec

addonHandler.initTranslation()


def build_report(plugin) -> str:
    lines: list[str] = []
    lines.append("RapidOCR diagnostic information")
    lines.append(f"Generation time:{time.strftime('%Y-%m-%d %H:%M:%S')}")
    lines.extend(bootstrap.describe_runtime())
    lines.append("")

    if plugin is None:
        lines.append(
            "Plugin status: Not initialized (either due to the Secure Desktop or because of loading failures)."
        )
        return "\n".join(lines)

    settings = plugin.settings()
    lines.append("Plugin status: Initialized")
    lines.append(
        "Service: enabled={enabled} exposeService={exposeService} preload={preloadOnStart}".format(
            enabled=settings.get("enabled"),
            exposeService=settings.get("exposeService"),
            preloadOnStart=settings.get("preloadOnStart"),
        )
    )
    lines.append(
        "Model library: {root} (verify={verify} requireVerified={require} fallback={fallback})".format(
            root=plugin.library().root,
            verify=settings.get("verifyModels"),
            require=settings.get("requireVerified"),
            fallback=settings.get("allowBundledFallback"),
        )
    )
    lines.append(f"Total model usage:{plugin.library().disk_usage() / 1_000_000:.1f} MB")

    lines.append("")
    lines.append("Engine:")
    status = plugin.engine().status()
    lines.append(f"  loaded={status.get('loaded')} models={status.get('models')}")
    lines.append(f"  stats={status.get('stats')} lastError={status.get('lastError')}")
    lines.append(f"  ignoredCallerParams={status.get('ignoredCallerParams')}")
    device = status.get("device") or {}
    lines.append(
        "Device: requested={requested} available={available} version={version}"
        "providers={providers} selectedDevice={deviceId} fallback={fallbackReason}".format(
            requested=device.get("requested"),
            available=device.get("available"),
            version=device.get("version"),
            providers=device.get("providers"),
            deviceId=device.get("deviceId"),
            fallbackReason=device.get("fallbackReason"),
        )
    )

    lines.append("")
    lines.append("Model List:")
    for entry in plugin.library().entries():
        verified = {True: "Verified", False: "Verification failed.", None: "Not verified"}[
            entry.verified
        ]
        lines.append(
            f"  [{entry.task}] {entry.path.name} source={entry.source} size={entry.size_bytes / 1_000_000:.1f}MB {verified} usable={entry.usable}"
        )
        for problem in entry.problems:
            lines.append(f"      ! {problem}")

    lines.append("")
    lines.append("Advanced parameters (-1 / empty = official default):")
    advanced = config_spec.load_advanced()
    overrides = {key: value for key, value in advanced.items() if value not in (-1, -1.0, "")}
    if overrides:
        lines.append("  " + " ".join(f"{key}={value}" for key, value in sorted(overrides.items())))
    else:
        lines.append("(All are default settings set by the official system.)")

    lines.append("")
    lines.append("Testing interface (only available for test builds):")
    try:
        from .testui import get_state

        state = get_state()
        lines.append(
            f"Loaded: {state.get('loaded')}  Settings panel: {state.get('panelInstalled')}"
        )
        lines.append(
            f"Shortcut key registration:{state.get('gestureRegistered')}  {state.get('gestures')}"
        )
        lines.append(f"Recent Activities:{state.get('lastAction')}")
        lines.append(f"Latest time:{state.get('lastTime')}")
        lines.append(f"Recent results:{state.get('lastResult')}")
        lines.append(f"Recent errors:{state.get('lastError')}")
    except ImportError:
        lines.append("(Service construction; no identification test interface available.)")
    except Exception as exc:  # noqa: BLE001 - diagnostics must never fail
        lines.append(f"Status reading failed:{exc}")

    try:
        import config

        logging_level = config.conf["general"].get("loggingLevel", "?")
        lines.append("")
        lines.append(
            f"NVDA log level:{logging_level}(When OFF, nvda.log will not record any plugin-related errors.)"
        )
    except Exception:
        pass
    lines.append("")
    lines.append(
        "Note: This report does not contain any text or screenshot images for identification purposes."
    )
    return "\n".join(lines)


def show_diagnostics(plugin, parent=None) -> None:
    report = build_report(plugin)
    try:
        from ui import browseableMessage

        browseableMessage(report, title=_("RapidOCR diagnostic information"), copyButton=True)
    except Exception:
        log.exception("rapidOcr: showing diagnostics failed")
        if parent is not None:
            wx.MessageBox(report, _("RapidOCR diagnostic information"), parent=parent)
