import { useState, useRef } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { UploadCloud, File, X, CheckCircle2, Loader2 } from 'lucide-react'
import { cn } from '@/lib/utils'

interface DocumentUploadZoneProps {
  onUpload: (file: File) => Promise<void>
  isUploading?: boolean
  className?: string
}

export function DocumentUploadZone({ onUpload, isUploading = false, className }: DocumentUploadZoneProps) {
  const [isDragging, setIsDragging] = useState(false)
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [uploadSuccess, setUploadSuccess] = useState(false)
  const fileInputRef = useRef<HTMLInputElement>(null)

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault()
    setIsDragging(true)
  }

  const handleDragLeave = (e: React.DragEvent) => {
    e.preventDefault()
    setIsDragging(false)
  }

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    setIsDragging(false)
    const file = e.dataTransfer.files[0]
    if (file && isValidFileType(file)) {
      setSelectedFile(file)
      setUploadSuccess(false)
    }
  }

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (file && isValidFileType(file)) {
      setSelectedFile(file)
      setUploadSuccess(false)
    }
  }

  const isValidFileType = (file: File) => {
    const validTypes = ['application/pdf', 'text/plain', 'text/markdown']
    return validTypes.includes(file.type) || file.name.endsWith('.md')
  }

  const handleUploadClick = async () => {
    if (!selectedFile) return
    try {
      await onUpload(selectedFile)
      setUploadSuccess(true)
      setTimeout(() => {
        setSelectedFile(null)
        setUploadSuccess(false)
      }, 3000)
    } catch (error) {
      console.error('Upload failed', error)
    }
  }

  return (
    <div className={cn("w-full max-w-xl mx-auto", className)}>
      <div 
        className={cn(
          "relative p-8 rounded-3xl border-2 border-dashed transition-all duration-300 flex flex-col items-center justify-center text-center glass-dark overflow-hidden",
          isDragging ? "border-primary bg-primary/5" : "border-border/60 hover:border-primary/50 hover:bg-secondary/10",
          (isUploading || uploadSuccess) ? "pointer-events-none" : "cursor-pointer"
        )}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        onClick={() => !selectedFile && fileInputRef.current?.click()}
      >
        <input 
          type="file" 
          ref={fileInputRef} 
          className="hidden" 
          accept=".pdf,.txt,.md"
          onChange={handleFileChange}
        />

        <AnimatePresence mode="wait">
          {!selectedFile && !uploadSuccess && (
            <motion.div 
              key="default"
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.9 }}
              className="flex flex-col items-center"
            >
              <div className="w-16 h-16 mb-4 rounded-full bg-primary/10 flex items-center justify-center text-primary">
                <UploadCloud className="w-8 h-8" />
              </div>
              <h3 className="text-lg font-semibold mb-1">Upload Knowledge Document</h3>
              <p className="text-sm text-muted-foreground mb-4">Drag & drop or click to select</p>
              <div className="flex gap-2">
                <span className="px-2 py-1 text-[10px] font-bold tracking-wider uppercase rounded bg-secondary text-secondary-foreground">PDF</span>
                <span className="px-2 py-1 text-[10px] font-bold tracking-wider uppercase rounded bg-secondary text-secondary-foreground">TXT</span>
                <span className="px-2 py-1 text-[10px] font-bold tracking-wider uppercase rounded bg-secondary text-secondary-foreground">MD</span>
              </div>
            </motion.div>
          )}

          {selectedFile && !uploadSuccess && (
            <motion.div 
              key="selected"
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, y: -10 }}
              className="flex flex-col items-center w-full"
            >
              <div className="w-full flex items-center justify-between p-4 rounded-xl bg-background border border-border/50 mb-6">
                <div className="flex items-center gap-3 overflow-hidden">
                  <div className="p-2 bg-primary/10 rounded-lg text-primary shrink-0">
                    <File className="w-5 h-5" />
                  </div>
                  <div className="flex flex-col items-start truncate">
                    <span className="text-sm font-semibold truncate w-full">{selectedFile.name}</span>
                    <span className="text-xs text-muted-foreground">{(selectedFile.size / 1024 / 1024).toFixed(2)} MB</span>
                  </div>
                </div>
                {!isUploading && (
                  <button 
                    onClick={(e) => { e.stopPropagation(); setSelectedFile(null); }}
                    className="p-2 text-muted-foreground hover:text-destructive transition-colors shrink-0"
                  >
                    <X className="w-4 h-4" />
                  </button>
                )}
              </div>
              
              <button 
                onClick={(e) => { e.stopPropagation(); handleUploadClick(); }}
                disabled={isUploading}
                className={cn(
                  "w-full py-3 px-6 rounded-xl font-semibold flex items-center justify-center gap-2 transition-all",
                  isUploading ? "bg-secondary text-muted-foreground" : "bg-primary text-primary-foreground hover:shadow-lg hover:shadow-primary/20 hover:-translate-y-0.5"
                )}
              >
                {isUploading ? (
                  <>
                    <Loader2 className="w-5 h-5 animate-spin" />
                    Processing & Indexing...
                  </>
                ) : (
                  <>
                    <UploadCloud className="w-5 h-5" />
                    Upload & Ingest
                  </>
                )}
              </button>
            </motion.div>
          )}

          {uploadSuccess && (
            <motion.div 
              key="success"
              initial={{ opacity: 0, scale: 0.8 }}
              animate={{ opacity: 1, scale: 1 }}
              className="flex flex-col items-center text-emerald-500"
            >
              <div className="w-16 h-16 mb-4 rounded-full bg-emerald-500/10 flex items-center justify-center">
                <CheckCircle2 className="w-8 h-8" />
              </div>
              <h3 className="text-lg font-semibold mb-1">Upload Successful!</h3>
              <p className="text-sm text-emerald-500/80">Document ingested into knowledge base.</p>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  )
}
