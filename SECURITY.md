# Security policy

## Supported versions

Security fixes are provided for the latest `1.x` release.

## Reporting a vulnerability

Please use **GitHub private vulnerability reporting** on this repository
(Security → Report a vulnerability). Do not open a public issue for a
vulnerability.

Include:

- Affected version and NVDA version.
- A description of the issue and impact.
- Reproduction steps or a minimal model/image if relevant.
- Whether the issue requires a malicious model file, a malicious add-on, or
  local access.

## Threat model

- **Model files are untrusted input.** ONNX parsing and inference run in native
  ONNX Runtime/OpenCV code. A malicious model can potentially crash or exploit
  the process. Only import models you trust; SHA-256 verification is an
  integrity check, not a safety guarantee.
- **Native crashes affect NVDA.** The V1 design runs inference in-process. A
  native crash in ONNX Runtime or OpenCV can terminate NVDA. This is a known,
  documented limitation.
- **No runtime network access.** The add-on does not send images, text, model
  paths, or usage data over the network. It has no telemetry.
- **Third-party add-on interaction.** The service is process-local and is
  exposed through a stable API. Other add-ons run with the same privileges as
  NVDA; the service does not sandbox callers.
- **Vendored runtime.** `globalPlugins/rapidOcr/lib` is generated from pinned
  wheels. Vulnerability reports about those components should also be sent to
  their upstream projects.

## What we will do

We will acknowledge a report, assess severity, prepare a fix and release, and
credit the reporter if desired. Please allow time for a coordinated disclosure.

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
