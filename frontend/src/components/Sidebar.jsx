import React, { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { 
  FileText, 
  UploadCloud, 
  Plus, 
  Trash2, 
  ChevronLeft, 
  ChevronRight, 
  Cpu, 
  Database, 
  ExternalLink 
} from "lucide-react";
import { cn } from "../lib/utils";

export default function Sidebar({ files, onUpload, onClear, loading }) {
  const [isCollapsed, setIsCollapsed] = useState(false);
  const [dragActive, setDragActive] = useState(false);

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") setDragActive(true);
    else if (e.type === "dragleave") setDragActive(false);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      onUpload(e.dataTransfer.files[0]);
    }
  };

  return (
    <motion.aside
      initial={false}
      animate={{ width: isCollapsed ? 80 : 320 }}
      className={cn(
        "relative flex h-full flex-col border-r bg-white/50 backdrop-blur-xl transition-all duration-300 dark:bg-slate-900/50",
        isCollapsed && "items-center"
      )}
    >
      {/* Header */}
      <div className="flex h-16 items-center justify-between px-4">
        {!isCollapsed && (
          <motion.div 
            initial={{ opacity: 0 }} 
            animate={{ opacity: 1 }}
            className="flex items-center gap-2"
          >
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-600 text-white shadow-lg shadow-blue-500/30">
              <Cpu size={18} />
            </div>
            <span className="text-lg font-bold tracking-tight text-slate-900 dark:text-white">
              SAP <span className="text-blue-600">AI</span>
            </span>
          </motion.div>
        )}
        <button
          onClick={() => setIsCollapsed(!isCollapsed)}
          className="flex h-8 w-8 items-center justify-center rounded-md border bg-white hover:bg-slate-50 dark:bg-slate-800 dark:hover:bg-slate-700"
        >
          {isCollapsed ? <ChevronRight size={16} /> : <ChevronLeft size={16} />}
        </button>
      </div>

      <div className="flex-1 overflow-y-auto px-3 py-4 space-y-6">
        {/* New Chat Button */}
        <button
          onClick={onClear}
          className={cn(
            "flex items-center gap-2 rounded-xl bg-slate-900 px-4 py-3 text-sm font-medium text-white transition-all hover:bg-slate-800 active:scale-95 dark:bg-blue-600 dark:hover:bg-blue-700",
            isCollapsed ? "justify-center px-0 w-10 h-10" : "w-full"
          )}
        >
          <Plus size={18} />
          {!isCollapsed && <span>New Conversation</span>}
        </button>

        {/* Upload Section */}
        {!isCollapsed && (
          <motion.div 
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="space-y-2"
          >
            <p className="px-2 text-[10px] font-bold uppercase tracking-wider text-slate-400">Knowledge Base</p>
            <div
              onDragEnter={handleDrag}
              onDragLeave={handleDrag}
              onDragOver={handleDrag}
              onDrop={handleDrop}
              className={cn(
                "group relative flex flex-col items-center justify-center rounded-xl border-2 border-dashed p-6 transition-all",
                dragActive ? "border-blue-500 bg-blue-50 dark:bg-blue-900/20" : "border-slate-200 hover:border-slate-300 dark:border-slate-800"
              )}
            >
              <UploadCloud className={cn("mb-2 transition-colors", dragActive ? "text-blue-600" : "text-slate-400 group-hover:text-slate-600")} size={24} />
              <p className="text-center text-xs text-slate-500">
                <span className="font-semibold text-blue-600">Click to upload</span> or drag and drop
              </p>
              <input
                type="file"
                className="absolute inset-0 cursor-pointer opacity-0"
                accept=".pdf"
                onChange={(e) => e.target.files?.[0] && onUpload(e.target.files[0])}
                disabled={loading}
              />
            </div>
          </motion.div>
        )}

        {/* File List */}
        <div className="space-y-1">
          {!isCollapsed && <p className="px-2 text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-2">Ingested Documents</p>}
          <AnimatePresence initial={false}>
            {files.map((file, idx) => (
              <motion.div
                key={file}
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -10 }}
                className={cn(
                  "group flex items-center gap-3 rounded-lg px-3 py-2 text-sm text-slate-600 transition-colors hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-slate-800",
                  isCollapsed && "justify-center"
                )}
              >
                <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-md bg-blue-50 text-blue-600 dark:bg-blue-900/30">
                  <FileText size={16} />
                </div>
                {!isCollapsed && (
                  <span className="flex-1 truncate font-medium">{file}</span>
                )}
              </motion.div>
            ))}
          </AnimatePresence>
          {!isCollapsed && files.length === 0 && (
            <p className="px-3 py-4 text-center text-xs text-slate-400 italic">No documents uploaded yet.</p>
          )}
        </div>
      </div>

      {/* Footer Info */}
      {!isCollapsed && (
        <div className="p-4">
          <div className="rounded-xl bg-slate-50 p-4 dark:bg-slate-800/50">
            <div className="flex items-center gap-2 text-xs font-semibold text-slate-900 dark:text-white">
              <Database size={14} className="text-blue-600" />
              <span>System Status</span>
            </div>
            <div className="mt-2 flex items-center gap-1.5">
              <div className="h-1.5 w-1.5 rounded-full bg-emerald-500 shadow-[0_0_8px_rgba(16,185,129,0.5)]" />
              <span className="text-[10px] text-slate-500">Engine Online</span>
            </div>
          </div>
        </div>
      )}
    </motion.aside>
  );
}
