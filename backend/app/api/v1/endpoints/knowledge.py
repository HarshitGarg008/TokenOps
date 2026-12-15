import logging
from typing import Annotated
from uuid import UUID

from fastapi import (
    APIRouter,
    File,
    HTTPException,
    Query,
    Response,
    UploadFile,
    status,
)

from app.api.dependencies import (
    AdminMembership,
    CurrentMembership,
    DatabaseSession,
)
from app.core.config import settings
from app.guardrails.engine import GuardrailViolation
from app.schemas.knowledge import (
    DocumentChunkResponse,
    DocumentResponse,
    RAGQueryRequest,
    RAGQueryResponse,
)
from app.services.budget_service import (
    BudgetExceededError,
    BudgetPricingUnavailableError,
)
from app.services.embedding_service import (
    DocumentNotFoundError,
    DocumentProcessingError,
    EmbeddingGenerationError,
    embedding_service,
)
from app.services.knowledge_service import (
    knowledge_service,
)
from app.services.rag_service import rag_service

router = APIRouter(
    prefix="/organizations/{organization_id}/knowledge",
    tags=["Knowledge Base"],
)


@router.post(
    "/documents",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    db: DatabaseSession,
    membership: AdminMembership,
    file: Annotated[UploadFile, File()],
):

    max_size = settings.RAG_MAX_FILE_SIZE_MB * 1024 * 1024

    try:
        content = await file.read(max_size + 1)

        if len(content) > max_size:
            raise HTTPException(
                status_code=413,
                detail="Document exceeds maximum file size.",
            )

        document = await knowledge_service.upload_document(
            db=db,
            organization_id=membership.organization_id,
            uploaded_by=membership.user_id,
            filename=file.filename or "",
            content=content,
        )

        return document

    except GuardrailViolation as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    finally:
        await file.close()


@router.post(
    "/documents/{document_id}/embed",
    response_model=DocumentResponse,
)
async def embed_document(
    document_id: UUID,
    db: DatabaseSession,
    membership: AdminMembership,
):

    try:
        return await embedding_service.process_document(
            db=db,
            organization_id=membership.organization_id,
            document_id=document_id,
        )

    except DocumentNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc

    except DocumentProcessingError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc

    except BudgetExceededError as exc:
        raise HTTPException(
            status_code=402,
            detail="Organization budget exceeded.",
        ) from exc

    except BudgetPricingUnavailableError as exc:
        raise HTTPException(
            status_code=503,
            detail="Budget pricing information unavailable.",
        ) from exc

    except EmbeddingGenerationError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc


@router.get(
    "/documents",
    response_model=list[DocumentResponse],
)
async def list_documents(
    db: DatabaseSession,
    membership: CurrentMembership,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
):

    return await knowledge_service.list_documents(
        db=db,
        organization_id=membership.organization_id,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/documents/{document_id}",
    response_model=DocumentResponse,
)
async def get_document(
    document_id: UUID,
    db: DatabaseSession,
    membership: CurrentMembership,
):

    document = await knowledge_service.get_document(
        db=db,
        organization_id=membership.organization_id,
        document_id=document_id,
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )

    return document


@router.get(
    "/documents/{document_id}/chunks",
    response_model=list[DocumentChunkResponse],
)
async def get_document_chunks(
    document_id: UUID,
    db: DatabaseSession,
    membership: AdminMembership,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
):

    document = await knowledge_service.get_document(
        db=db,
        organization_id=membership.organization_id,
        document_id=document_id,
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )

    return await knowledge_service.get_document_chunks(
        db=db,
        organization_id=membership.organization_id,
        document_id=document_id,
        limit=limit,
        offset=offset,
    )


@router.delete(
    "/documents/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_document(
    document_id: UUID,
    db: DatabaseSession,
    membership: AdminMembership,
):

    deleted = await knowledge_service.delete_document(
        db=db,
        organization_id=membership.organization_id,
        document_id=document_id,
    )

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/query",
    response_model=RAGQueryResponse,
)
async def query_knowledge_base(
    request: RAGQueryRequest,
    db: DatabaseSession,
    membership: AdminMembership,
):

    try:
        return await rag_service.query(
            db=db,
            organization_id=membership.organization_id,
            request=request,
        )

    except BudgetExceededError as exc:
        raise HTTPException(
            status_code=402,
            detail="Organization budget exceeded.",
        ) from exc

    except BudgetPricingUnavailableError as exc:
        raise HTTPException(
            status_code=503,
            detail="Budget pricing information unavailable.",
        ) from exc

    except ValueError as exc:
        await db.rollback()

        logger.warning(
            "Invalid RAG request or configuration: %s",
            type(exc).__name__,
        )

        raise HTTPException(
            status_code=400,
            detail="Invalid question or RAG configuration.",
        ) from exc

    except HTTPException:
        raise

    except Exception as exc:
        await db.rollback()

        logger.exception("RAG query failed.")

        raise HTTPException(
            status_code=502,
            detail="Unable to generate knowledge base answer.",
        ) from exc


logger = logging.getLogger(__name__)
