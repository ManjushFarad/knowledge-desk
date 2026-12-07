# Knowledge Desk
### RAG-Based Document Intelligence & Knowledge Platform

**Your Documents. One Intelligent Conversation.**

An AI-powered platform that transforms uploaded documents into a searchable knowledge base using Retrieval-Augmented Generation (RAG). Upload, organize, and interact with your documents through contextual AI conversations with source citations.

---

## Features

### Document Ingestion & Processing
- Supports PDF, DOCX, PPTX, XLSX, CSV, Markdown, TXT, and image files.
- OCR support for scanned documents and images.
- Automated text extraction, chunking, and embedding generation.
- Configurable chunk size and overlap.

### Retrieval-Augmented Generation
- LangGraph-powered RAG workflow.
- Semantic search using Gemini embeddings and Qdrant.
- Context-aware responses using Gemini Flash-Lite.
- Source citations for retrieved information.
- Streaming AI responses.

### Knowledge Management
- Create and manage document collections.
- Collection-based document retrieval and conversations.
- Document upload and indexing status tracking.
- Persistent document and conversation history.

### User Experience
- Guest-first account experience.
- User-isolated documents, collections, conversations, and vector data.
- React-based conversational interface.
- Document management dashboard.
- Light and dark themes.
- Responsive application layout.

---

## Technology Stack

| Category | Technologies |
|---|---|
| Frontend | React, JavaScript, Vite |
| Backend | Python, FastAPI |
| AI Orchestration | LangGraph |
| LLM | Google Gemini 3.5 Flash-Lite |
| Embeddings | Gemini Embedding 001 |
| Vector Database | Qdrant |
| Relational Database | PostgreSQL |
| ORM | SQLAlchemy |
| Database Migrations | Alembic |
| Document Processing | PyMuPDF, python-docx, python-pptx, openpyxl, pandas |
| OCR | Tesseract OCR, Pytesseract |
| Containerization | Docker, Docker Compose |

---

## Architecture

```mermaid
flowchart TD
    A[User] --> B[React Frontend]
    B --> C[FastAPI Backend]

    C --> D[Authentication & API Layer]
    D --> E[Document Processing]
    D --> F[Collection Management]
    D --> G[Chat API]

    E --> H[Text Extraction & OCR]
    H --> I[Chunking]
    I --> J[Gemini Embeddings]
    J --> K[(Qdrant Vector Database)]
    E --> L[(PostgreSQL)]

    G --> M[LangGraph RAG Workflow]
    M --> N[Semantic Retrieval]
    N --> K
    N --> O[Retrieved Context]
    O --> P[Gemini Flash-Lite]
    P --> Q[Streamed Answer & Citations]
    Q --> B
```

### RAG Pipeline

1. **Document Upload:** Upload supported documents through the application.
2. **Text Extraction:** Extract content using document processing libraries and OCR.
3. **Chunking:** Split extracted content into smaller, overlapping chunks.
4. **Embedding Generation:** Generate vector embeddings using Gemini Embedding 001.
5. **Vector Storage:** Store embeddings and document metadata in Qdrant.
6. **Semantic Retrieval:** Retrieve relevant passages based on user queries.
7. **Answer Generation:** Use LangGraph and Gemini Flash-Lite to generate contextual responses.
8. **Source Citations:** Display references to supporting documents.

---

## Project Structure

```text
knowledge-desk/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── workflows/
│   │   ├── config.py
│   │   └── main.py
│   ├── alembic/
│   ├── alembic.ini
│   ├── Dockerfile
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   └── Dockerfile.frontend
│
├── .env.example
├── docker-compose.yml
├── Dockerfile.render
└── render.yaml
```

---

## Future Enhancements

- Hybrid search combining semantic and keyword retrieval.
- Cross-encoder reranking for improved retrieval relevance.
- Advanced document and table extraction.
- RAG evaluation using Precision@K and Recall@K.
- Conversational memory and contextual follow-up questions.
- RAG pipeline monitoring and observability.

---

## Author

**Manjush Farad**

Computer Engineering Graduate | AI Developer | Full-Stack Developer

GitHub: [@ManjushFarad](https://github.com/ManjushFarad)