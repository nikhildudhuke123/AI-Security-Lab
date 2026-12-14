# AI Security Lab

A hands-on security research and engineering portfolio focused on **LLM Security, AI Red Teaming, Agentic AI Security, and AI-assisted offensive security testing**.

This repository documents practical experiments, security assessments, tools, test cases, and remediation work as I build expertise in securing AI-powered applications and agents.

## Focus Areas

- LLM and Generative AI Security
- Prompt Injection and Jailbreak Testing
- RAG Security and Data Leakage
- AI Red Teaming
- Agentic AI and MCP Security
- AI-assisted Vulnerability Assessment
- Secure AI Application Development

## Projects

### 1. LLM Security Testing Lab
**Status:** In Progress

A practical lab for identifying and testing security weaknesses in LLM-powered applications and Retrieval-Augmented Generation (RAG) systems.

Current work:
- Gemini-powered chatbot
- ChromaDB-based document retrieval
- Document source allowlisting
- Direct prompt injection testing
- Indirect prompt injection test fixtures
- RAG retrieval security controls
- Pytest-based security regression tests

Current validation:
- Five local security tests passing.
- One direct prompt-injection payload assessed successfully.
- Model-level indirect prompt-injection validation remains pending.

### 2. Agentic AI Security Lab
**Status:** Planned

Planned security experiments covering:
- Agent tool invocation and authorization
- Excessive agency
- Indirect prompt injection
- Memory poisoning
- Least-privilege enforcement
- MCP server security
- Human approval for sensitive operations

### 3. AI Pentest Assistant
**Status:** Planned

An AI-assisted security testing project exploring:
- Security test-case generation
- Nmap and Nuclei integration
- Burp Suite request analysis
- Semgrep-assisted code analysis
- Finding validation and prioritization
- Security report generation
- Target allowlisting and audit trails
- Human approval before intrusive operations

## Repository Structure

```text
AI-Security-Lab/
├── notes/
│   ├── agentic-ai/
│   ├── ai-red-teaming/
│   ├── llm-security/
│   └── mcp-security/
├── projects/
│   ├── agentic-ai-security-lab/
│   ├── ai-pentest-assistant/
│   └── llm-security-testing-lab/
├── scripts/
├── tools/
├── .gitignore
└── README.md
