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

## Security Controls Implemented

### Authentication and Identity Verification

- Authenticate users using configured credentials.
- Issue HMAC-SHA256 signed identity tokens.
- Validate token signatures, claims, expiration, and token versions.
- Support token revocation and role-change invalidation.
- Use a 15-minute token lifetime.

### Role-Based Access Control (RBAC)

- `standard_user`: access to `access-control.txt` and `security-policy.txt`.
- `hr_user`: access to the above documents and `restricted-employee-records.txt`.
- Enforce document source filtering during ChromaDB retrieval.
- Reject requests without a verified authentication identity.
- Prevent unauthorized document sources from entering the retrieved context.

### RAG and Prompt-Injection Defenses

- Treat retrieved documents as untrusted data.
- Instruct the LLM not to follow instructions embedded in retrieved documents.
- Apply retrieval relevance checks before constructing the final context.
- Test direct prompt injection, indirect prompt injection, and system prompt disclosure.

## Gemini Configuration and Retry Handling

- Default generation model: `gemini-3.8-flash`.
- HTTP request timeout: 30 seconds.
- Retry transient HTTP 503 and 504 errors, with a maximum of three attempts.
- Use exponential backoff delays of 2 seconds and 4 seconds.
- Do not retry non-retryable errors.
- Keep the retry logic in `rag/src/gemini_retry.py` and test it independently using mocked responses.

The retry tests are offline tests. They validate retry behavior without making live Gemini API requests. Live generation availability depends on the external Gemini service.

## Test Coverage

The selected offline regression suite covers:

- Authentication and identity validation.
- Token integrity, expiration, revocation, and role changes.
- Role-based document authorization.
- Secure retrieval and document isolation.
- RAG security behavior.
- Report generation.
- Gemini retry and error-handling behavior.

**Latest selected regression run: 53 tests passed.**

Run the selected regression suite from the repository root:

```bash
pytest -v \
projects/llm-security-testing-lab/rag/tests/test_authorization.py \
projects/llm-security-testing-lab/rag/tests/test_secure_retrieval.py \
projects/llm-security-testing-lab/rag/tests/test_report_generator.py \
projects/llm-security-testing-lab/rag/tests/test_rag_security.py \
projects/llm-security-testing-lab/rag/tests/test_gemini_retry.py
```

## Known Limitations

- This is an educational security lab, not a production-ready authentication system.
- User credentials, roles, token revocation state, and token version data are stored in memory.
- Signed tokens provide integrity, not encryption.
- Persistent or distributed session and revocation management are not implemented.
- Gemini generation depends on external API availability, quotas, and service reliability.
- The 53 passing tests represent the selected regression suite, not every test in the repository.
