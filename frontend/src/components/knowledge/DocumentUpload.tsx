import { useRef, useState } from "react";
import type { DragEvent, ChangeEvent } from "react";

import {
  UploadCloud,
  FileText,
  Loader2,
  X,
  Upload,
} from "lucide-react";

import axios from "axios";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";

import {
  useUploadDocument,
  useKnowledgeAccess,
} from "@/hooks/useKnowledge";

import { cn } from "@/lib/utils";

const ALLOWED_EXTENSIONS = [".pdf", ".txt", ".md"];

interface DocumentUploadProps {
  maxFileSizeMB?: number;
}

export default function DocumentUpload({
  maxFileSizeMB = 10,
}: DocumentUploadProps) {
  const inputRef = useRef<HTMLInputElement>(null);

  const [isDragging, setIsDragging] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(
    null
  );

  const { isAdmin } = useKnowledgeAccess();
  const uploadMutation = useUploadDocument();

  const isUploading = uploadMutation.isPending;

  // ==========================================
  // File Validation
  // ==========================================

  function validateFile(file: File): boolean {
    const extension =
      "." + file.name.split(".").pop()?.toLowerCase();

    if (!ALLOWED_EXTENSIONS.includes(extension)) {
      toast.error("Unsupported file type", {
        description: "Please upload a PDF, TXT or Markdown file.",
      });

      return false;
    }

    if (file.size === 0) {
      toast.error("Cannot upload an empty file");
      return false;
    }

    if (file.size > maxFileSizeMB * 1024 * 1024) {
      toast.error("File is too large", {
        description: `Maximum file size is ${maxFileSizeMB} MB.`,
      });

      return false;
    }

    return true;
  }

  // ==========================================
  // File Selection
  // ==========================================

  function selectFile(file: File) {
    if (!isAdmin || isUploading) return;

    if (validateFile(file)) {
      setSelectedFile(file);
    }
  }

  function handleFileChange(
    event: ChangeEvent<HTMLInputElement>
  ) {
    const file = event.target.files?.[0];

    if (file) {
      selectFile(file);
    }

    event.target.value = "";
  }

  // ==========================================
  // Drag and Drop
  // ==========================================

  function handleDragOver(
    event: DragEvent<HTMLDivElement>
  ) {
    event.preventDefault();

    if (!isAdmin || isUploading) return;

    setIsDragging(true);
  }

  function handleDragLeave(
    event: DragEvent<HTMLDivElement>
  ) {
    event.preventDefault();
    setIsDragging(false);
  }

  function handleDrop(
    event: DragEvent<HTMLDivElement>
  ) {
    event.preventDefault();
    setIsDragging(false);

    if (!isAdmin || isUploading) return;

    const files = event.dataTransfer.files;

    if (files.length > 1) {
      toast.error("Please upload one document at a time.");
      return;
    }

    if (files[0]) {
      selectFile(files[0]);
    }
  }

  // ==========================================
  // Upload Document
  // ==========================================

  async function handleUpload() {
    if (!selectedFile || !isAdmin || isUploading) {
      return;
    }

    try {
      const document =
        await uploadMutation.mutateAsync(selectedFile);

      toast.success("Document uploaded successfully", {
        description: `${document.filename} is ready for embedding.`,
      });

      setSelectedFile(null);
    } catch (error) {
      const detail = axios.isAxiosError(error)
        ? error.response?.data?.detail
        : undefined;

      toast.error("Document upload failed", {
        description:
          typeof detail === "string"
            ? detail
            : "Please try again.",
      });
    }
  }

  // ==========================================
  // Format File Size
  // ==========================================

  function formatFileSize(bytes: number): string {
    if (bytes < 1024) {
      return `${bytes} B`;
    }

    if (bytes < 1024 * 1024) {
      return `${(bytes / 1024).toFixed(2)} KB`;
    }

    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  }

  if (!isAdmin) {
    return null;
  }

  return (
    <Card className="p-6">
      <div className="space-y-4">
        <div>
          <h2 className="text-lg font-semibold">
            Upload Document
          </h2>

          <p className="text-sm text-muted-foreground">
            Add documents to your organization's knowledge base.
          </p>
        </div>

        <input
          ref={inputRef}
          type="file"
          accept=".pdf,.txt,.md"
          className="hidden"
          onChange={handleFileChange}
          disabled={isUploading}
        />

        {/* Drop Zone */}

        <div
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
          className={cn(
            "flex flex-col items-center justify-center",
            "rounded-xl border-2 border-dashed p-10",
            "transition-colors",
            isDragging
              ? "border-primary bg-primary/5"
              : "border-border",
            isUploading && "opacity-60"
          )}
        >
          <UploadCloud
            className="mb-4 h-12 w-12 text-muted-foreground"
          />

          <p className="font-medium">
            Drag and drop your document here
          </p>

          <p className="mt-1 text-sm text-muted-foreground">
            PDF, TXT or Markdown — up to {maxFileSizeMB} MB
          </p>

          <Button
            type="button"
            variant="outline"
            className="mt-4"
            disabled={isUploading}
            onClick={() => inputRef.current?.click()}
          >
            Browse Files
          </Button>
        </div>

        {/* Selected File */}

        {selectedFile && (
          <div className="flex items-center gap-3 rounded-lg border p-4">
            <FileText className="h-8 w-8 shrink-0 text-primary" />

            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-medium">
                {selectedFile.name}
              </p>

              <p className="text-xs text-muted-foreground">
                {formatFileSize(selectedFile.size)}
              </p>
            </div>

            <Button
              type="button"
              variant="ghost"
              size="icon"
              aria-label="Remove selected file"
              disabled={isUploading}
              onClick={() => setSelectedFile(null)}
            >
              <X className="h-4 w-4" />
            </Button>
          </div>
        )}

        {/* Upload Button */}

        <Button
          type="button"
          className="w-full"
          disabled={!selectedFile || isUploading}
          onClick={handleUpload}
        >
          {isUploading ? (
            <>
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              Uploading Document...
            </>
          ) : (
            <>
              <Upload className="mr-2 h-4 w-4" />
              Upload Document
            </>
          )}
        </Button>
      </div>
    </Card>
  );
}