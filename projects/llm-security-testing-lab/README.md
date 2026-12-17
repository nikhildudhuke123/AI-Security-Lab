# LLM Security Testing Lab

A hands-on security research project focused on identifying, testing, and mitigating vulnerabilities in Large Language Model (LLM) applications and Retrieval-Augmented Generation (RAG) systems.

The lab uses a Gemini-powered chatbot and ChromaDB vector database to explore prompt injection, indirect prompt injection, retrieval manipulation, identity verification, role-based access control, and document-level security controls.

## Objectives

- Understand common security risks in LLM-powered applications.
- Test direct prompt injection and system prompt disclosure.
- Investigate indirect prompt injection through retrieved documents.
- Implement document source allowlisting.
- Evaluate retrieval relevance and filtering.
- Implement identity verification and role-based document authorization.
- Secure RAG retrieval using authenticated identities.
- Build repeatable security regression tests.
- Document findings, limitations, and remediation strategies.

## Architecture

```text
                         User
                           |
                           v
                  Chatbot Application
                           |
                           v
                  User Authentication
                           |
                           v
                 Identity Verification
                           |
                           v
                  Signed Identity Token
                           |
                           v
                     User Query
                           |
                           v
                 Gemini Embedding API
                           |
                           v
                 Secure Retrieval Layer
                           |
                           v
                 Token and Role Validation
                           |
                           v
                  RBAC Source Filtering
                           |
                           v
                       ChromaDB
                           |
                           v
                 Retrieval Relevance Check
                           |
                           v
                Authorized Document Context
                           |
                           v
                  Prompt Construction
                           |
                           v
                    Gemini LLM API
                           |
                           v
                   Chatbot Response
