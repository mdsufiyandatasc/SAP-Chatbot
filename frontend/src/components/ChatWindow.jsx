import React, { useRef, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Sparkles, Bot, MessageSquare } from "lucide-react";
import MessageBubble from "./MessageBubble";

export default function ChatWindow({ messages, loading }) {
  const scrollRef = useRef(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, loading]);

  return (
    <div className="relative flex flex-1 flex-col overflow-hidden bg-white dark:bg-slate-900">
      {/* Empty State */}
      {messages.length === 0 && (
        <div className="flex flex-1 flex-col items-center justify-center p-6 text-center">
          <motion.div
            initial={{ scale: 0.8, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            transition={{ duration: 0.5 }}
            className="mb-6 flex h-20 w-20 items-center justify-center rounded-2xl bg-blue-50 text-blue-600 dark:bg-blue-900/20"
          >
            <Bot size={40} />
          </motion.div>
          <motion.h2
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2 }}
            className="text-2xl font-bold text-slate-900 dark:text-white"
          >
            How can I help you today?
          </motion.h2>
          <motion.p
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.3 }}
            className="mt-2 max-w-sm text-slate-500"
          >
            Ask anything about your indexed SAP documents or upload a new PDF to get started.
          </motion.p>
          
          <motion.div 
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.5 }}
            className="mt-10 grid w-full max-w-2xl grid-cols-1 gap-4 sm:grid-cols-2"
          >
            {[
              "Explain time tracking configuration",
              "Summarize the key SAP features",
              "What are the setup steps?",
              "Review user management settings"
            ].map((suggestion, i) => (
              <div 
                key={i}
                className="flex items-center gap-3 rounded-xl border border-slate-200 p-4 text-left text-sm text-slate-600 transition-all hover:border-blue-300 hover:bg-blue-50/50 dark:border-slate-800 dark:text-slate-400 dark:hover:border-blue-900/50 dark:hover:bg-blue-900/10 cursor-pointer"
              >
                <MessageSquare size={16} className="text-blue-500" />
                {suggestion}
              </div>
            ))}
          </motion.div>
        </div>
      )}

      {/* Message List */}
      <div 
        ref={scrollRef}
        className="flex-1 overflow-y-auto"
      >
        <AnimatePresence initial={false}>
          {messages.map((msg, idx) => (
            <MessageBubble key={msg.id} message={msg} />
          ))}
        </AnimatePresence>

        {loading && (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="flex gap-4 bg-slate-50/50 px-4 py-8 md:px-6 dark:bg-slate-800/30 backdrop-blur-sm"
          >
            <div className="mx-auto flex w-full max-w-4xl gap-4 md:gap-6">
              <div className="flex h-10 w-10 shrink-0 animate-pulse items-center justify-center rounded-lg bg-blue-600 text-white">
                <Sparkles size={20} />
              </div>
              <div className="flex flex-1 flex-col gap-3 pt-2">
                <div className="h-4 w-24 animate-pulse rounded bg-slate-200 dark:bg-slate-700" />
                <div className="space-y-2">
                  <div className="h-4 w-full animate-pulse rounded bg-slate-200 dark:bg-slate-700" />
                  <div className="h-4 w-[90%] animate-pulse rounded bg-slate-200 dark:bg-slate-700" />
                  <div className="h-4 w-[75%] animate-pulse rounded bg-slate-200 dark:bg-slate-700" />
                </div>
              </div>
            </div>
          </motion.div>
        )}
      </div>
    </div>
  );
}
