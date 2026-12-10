# AgentDR — PRD pointer

The authoritative PRD for AgentDR lives as a shared doc (AIEM + ADR — Product
Requirements Document). This file is the in-repo stub so the component carries
the same four-doc set as the broker.

Summary: AgentDR is the detection-and-response layer of the Bulletproof suite.
It fills the gap between agent observability (watches, cannot enforce) and
inline guardrails (filter one call, cannot correlate or contain). Its
differentiator is identity-bound containment via the Agent Authorization
Broker, with which it is co-designed.

Keep this file in sync with the shared PRD's "Build approach" and "Packaging
and Bulletproof integration" sections.
