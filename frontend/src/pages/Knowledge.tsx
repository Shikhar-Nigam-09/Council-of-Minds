import { BookOpen, FileText, Trash2, Loader2 } from 'lucide-react'
import { DocumentUploadZone } from '@/components/ui/DocumentUploadZone'
import { useUploadDocument, useDocuments, useDeleteDocument } from '@/hooks/useApi'
import { useQueryClient } from '@tanstack/react-query'

export default function Knowledge() {
  const queryClient = useQueryClient()
  const uploadMutation = useUploadDocument()
  const deleteMutation = useDeleteDocument()
  const { data: docsData, isLoading } = useDocuments()

  const handleUpload = async (file: File) => {
    await uploadMutation.mutateAsync(file)
    queryClient.invalidateQueries({ queryKey: ['documents'] })
  }

  const handleDelete = async (id: string) => {
    if (!window.confirm("Delete this document from the knowledge base?")) return
    
    console.log("DELETE CLICKED", id)
    
    // Save previous state for rollback
    const previousDocs = queryClient.getQueryData(['documents'])
    
    // Optimistic UI update
    queryClient.setQueryData(['documents'], (oldData: any) => {
      if (!oldData?.documents) return oldData;
      return {
        ...oldData,
        documents: oldData.documents.filter((doc: any) => doc.document_id !== id),
        total: Math.max(0, (oldData.total || 1) - 1)
      };
    });

    try {
      await deleteMutation.mutateAsync(id)
    } catch (error) {
      console.error("Failed to delete document:", error)
      // Rollback on error
      queryClient.setQueryData(['documents'], previousDocs)
    } finally {
      queryClient.invalidateQueries({ queryKey: ['documents'] })
    }
  }

  return (
    <div className="h-full flex flex-col gap-6">
      <div className="flex items-center gap-3 shrink-0">
        <div className="p-3 bg-primary/10 rounded-xl">
          <BookOpen className="w-6 h-6 text-primary" />
        </div>
        <h1 className="text-3xl font-bold tracking-tight">Knowledge Base</h1>
      </div>
      
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 flex-1 min-h-0">
        <div className="lg:col-span-1 rounded-2xl border border-border/50 glass p-8 flex flex-col items-center justify-start">
          <div className="w-full text-center mb-8">
            <h2 className="text-xl font-bold mb-2">Grow the Council's Mind</h2>
            <p className="text-muted-foreground text-sm">
              Upload text, markdown, or PDF documents. The contents will be embedded and injected into FAISS.
            </p>
          </div>

          <DocumentUploadZone 
            onUpload={handleUpload} 
            isUploading={uploadMutation.isPending} 
          />

          {uploadMutation.isError && (
            <div className="mt-6 p-4 rounded-xl bg-destructive/10 text-destructive text-sm font-medium border border-destructive/20 w-full text-center">
              Upload failed. Please try again.
            </div>
          )}
        </div>

        <div className="lg:col-span-2 rounded-2xl border border-border/50 glass p-6 flex flex-col overflow-hidden">
          <h2 className="text-xl font-bold mb-4 shrink-0">Indexed Documents</h2>
          
          <div className="flex-1 overflow-y-auto pr-2 space-y-3">
            {isLoading && (
              <div className="flex items-center justify-center h-full text-muted-foreground">
                <Loader2 className="w-8 h-8 animate-spin" />
              </div>
            )}
            
            {!isLoading && (!docsData?.documents || docsData.documents.length === 0) && (
              <div className="flex items-center justify-center h-full text-muted-foreground border border-dashed border-border/50 rounded-xl">
                No documents indexed yet. Upload one to begin.
              </div>
            )}

            {!isLoading && docsData?.documents?.map((doc: any) => (
              <div key={doc.document_id} className="p-4 rounded-xl border border-border/50 bg-secondary/20 flex items-center justify-between group hover:bg-secondary/40 transition-colors">
                <div className="flex items-center gap-3 overflow-hidden">
                  <div className="p-2 bg-primary/10 text-primary rounded-lg shrink-0">
                    <FileText className="w-5 h-5" />
                  </div>
                  <div className="min-w-0">
                    <h4 className="font-semibold truncate" title={doc.filename}>{doc.filename}</h4>
                    <div className="flex items-center gap-3 text-xs text-muted-foreground mt-1">
                      <span className="uppercase">{doc.file_type}</span>
                      <span>•</span>
                      <span>{doc.file_size_kb} KB</span>
                      <span>•</span>
                      <span>{doc.chunk_count} chunks</span>
                      <span>•</span>
                      <span className={`capitalize ${doc.status === 'indexed' ? 'text-emerald-500' : doc.status === 'error' ? 'text-destructive' : 'text-amber-500'}`}>
                        {doc.status}
                      </span>
                    </div>
                  </div>
                </div>
                
                <button 
                  onClick={() => handleDelete(doc.document_id)}
                  disabled={deleteMutation.isPending}
                  className="p-2 text-muted-foreground hover:text-destructive hover:bg-destructive/10 rounded-lg transition-colors shrink-0 disabled:opacity-50"
                  title="Delete Document"
                >
                  <Trash2 className="w-5 h-5" />
                </button>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
