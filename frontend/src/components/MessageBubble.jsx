import React from "react";
import { motion } from "framer-motion";
import ReactMarkdown from "react-markdown";
import { User, Cpu, Info, FileSearch } from "lucide-react";
import { cn } from "../lib/utils";

export default function MessageBubble({ message }) {
  const isUser = message.role === "user";

  return (
    <motion.div
      initial={{ opacity: 0, y: 20, scale: 0.95 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      className={cn(
        "flex w-full gap-4 px-4 py-6 md:px-6",
        isUser ? "bg-transparent" : "bg-slate-50/50 dark:bg-slate-800/30 backdrop-blur-sm"
      )}
    >
      <div className="mx-auto flex w-full max-w-4xl gap-4 md:gap-6">
        {/* Avatar */}
        <div
          className={cn(
            "flex h-8 w-8 shrink-0 select-none items-center justify-center rounded-lg shadow-sm md:h-10 md:w-10",
            isUser 
              ? "bg-slate-900 text-white dark:bg-slate-700" 
              : "bg-blue-600 text-white"
          )}
        >
          {isUser ? <User size={20} /> : <Cpu size={20} />}
        </div>

        {/* Content */}
        <div className="flex-1 space-y-4 overflow-hidden">
          <div className="flex items-center gap-2">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-500">
              {isUser ? "You" : "SAP Assistant"}
            </span>
          </div>

          <div className={cn(
            "prose prose-slate dark:prose-invert max-w-none break-words text-sm leading-7 md:text-base",
            isUser ? "text-slate-700 dark:text-slate-300" : "text-slate-900 dark:text-white"
          )}>
            <ReactMarkdown
              components={{
                p: ({ children }) => <p className="mb-4 last:mb-0">{children}</p>,
                ul: ({ children }) => <ul className="mb-4 list-disc pl-4">{children}</ul>,
                ol: ({ children }) => <ol className="mb-4 list-decimal pl-4">{children}</ol>,
                li: ({ children }) => <li className="mb-1">{children}</li>,
                h3: ({ children }) => <h3 className="mb-2 text-lg font-bold">{children}</h3>,
                code: ({ children }) => (
                  <code className="rounded bg-slate-200 px-1.5 py-0.5 font-mono text-sm dark:bg-slate-800">
                    {children}
                  </code>
                ),
              }}
            >
              {message.text}
            </ReactMarkdown>
          </div>

          {/* Sources */}
          {!isUser && message.sources && message.sources.length > 0 && (
            <motion.div 
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="mt-4 flex flex-wrap gap-2"
            >
              <div className="flex items-center gap-1 text-[10px] font-bold uppercase tracking-widest text-slate-400">
                <FileSearch size={12} />
                Sources
              </div>
              <div className="flex flex-wrap gap-2 w-full">
                {message.sources.map((source, i) => (
                  <div
                    key={i}
                    className="flex items-center gap-1.5 rounded-full border border-blue-100 bg-blue-50/50 px-2.5 py-1 text-[11px] font-medium text-blue-700 dark:border-blue-900/30 dark:bg-blue-900/20 dark:text-blue-400"
                  >
                    <div className="h-1 w-1 rounded-full bg-blue-400" />
                    {source}
                  </div>
                ))}
              </div>
            </motion.div>
          )}

          {message.error && (
            <div className="mt-2 flex items-center gap-2 rounded-lg border border-red-100 bg-red-50 p-3 text-sm text-red-700 dark:border-red-900/30 dark:bg-red-900/20 dark:text-red-400">
              <Info size={16} />
              <span>{message.text}</span>
            </div>
          )}
        </div>
      </div>
    </motion.div>
  );
}
