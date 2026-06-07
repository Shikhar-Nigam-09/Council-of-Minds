import asyncio
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.core.database import AsyncSessionLocal
from app.services import document_service
from app.models.user import User
from app.models.document import UploadedDocument, DocumentChunk

async def debug_get_docs():
    async with AsyncSessionLocal() as db:
        res = await db.execute(select(User))
        user = res.scalars().first()
        if not user:
            print("No users found.")
            return

        print(f"Testing for user: {user.id}")
        
        # Insert a dummy doc
        doc_id = str(uuid.uuid4())
        doc = UploadedDocument(id=doc_id, user_id=user.id, filename="debug.txt", file_path="/dev/null", file_type="txt", status="indexed")
        db.add(doc)
        
        # Insert a dummy chunk
        chunk = DocumentChunk(id=str(uuid.uuid4()), document_id=doc_id, user_id=user.id, chunk_index=0, chunk_text="hello world", token_count=2)
        db.add(chunk)
        
        await db.commit()
        
        try:
            docs = await document_service.get_user_documents(db, user.id)
            print(f"Found {len(docs)} documents.")
            
            for d in docs:
                print(f"Doc: {d.filename}, chunks: {len(d.chunks)}")
        except Exception as e:
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(debug_get_docs())
