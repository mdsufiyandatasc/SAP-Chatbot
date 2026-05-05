import React, { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Send, Sparkles, AlertCircle } from "lucide-react";
import Sidebar from "./components/Sidebar";
import ChatWindow from "./components/ChatWindow";
import { cn } from "./lib/utils";

const API_BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

function makeId() {
  return window.crypto?.randomUUID() || Math.random().toString(36).substring(2);
}

export default function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [files, setFiles] = useState([]);
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState(null);

  // Fetch file list on mount
  useEffect(() => {
    fetchFiles();
  }, []);

  const fetchFiles = async () => {
    try {
      const res = await fetch(`${API_BASE_URL}/files`);
      const data = await res.json();
      setFiles(data.files || []);
    } catch (err) {
      console.error("Failed to fetch files:", err);
    }
  };

  const handleUpload = async (file) => {
    setUploading(true);
    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await fetch(`${API_BASE_URL}/upload`, {
        method: "POST",
        body: formData,
      });
      if (!res.ok) throw new Error("Upload failed");
      await fetchFiles();
      // Add a system message about the successful upload
      setMessages(prev => [...prev, {
        id: makeId(),
        role: "assistant",
        text: `Successfully indexed **${file.name}**. You can now ask questions about its content.`,
        sources: []
      }]);
    } catch (err) {
      setError("Upload failed. Please try again.");
      setTimeout(() => setError(null), 5000);
    } finally {
      setUploading(false);
    }
  };

  const handleSend = async (e) => {
    e?.preventDefault();
    const text = input.trim();
    if (!text || loading) return;

    const userMessage = { id: makeId(), role: "user", text };
    setMessages(prev => [...prev, userMessage]);
    setInput("");
    setLoading(true);

    try {
      const res = await fetch(`${API_BASE_URL}/ask`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: text }),
      });
      const data = await res.json();

      if (!res.ok) throw new Error(data.error || "Failed to get answer");

      setMessages(prev => [...prev, {
        id: makeId(),
        role: "assistant",
        text: data.answer,
        sources: data.sources || []
      }]);
    } catch (err) {
      setMessages(prev => [...prev, {
        id: makeId(),
        role: "assistant",
        text: err.message,
        error: true
      }]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex h-screen w-full overflow-hidden bg-slate-50 font-sans text-slate-900 dark:bg-slate-950 dark:text-slate-100">
      <Sidebar 
        files={files} 
        onUpload={handleUpload} 
        onClear={() => setMessages([])} 
        loading={uploading} 
      />

      <main className="relative flex flex-1 flex-col overflow-hidden">
        {/* Error Toast */}
        <AnimatePresence>
          {error && (
            <motion.div
              initial={{ opacity: 0, y: -20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              className="absolute left-1/2 top-4 z-50 flex -translate-x-1/2 items-center gap-2 rounded-full bg-red-600 px-4 py-2 text-sm font-medium text-white shadow-lg"
            >
              <AlertCircle size={16} />
              {error}
            </motion.div>
          )}
        </AnimatePresence>

        <ChatWindow messages={messages} loading={loading} />

        {/* Input Bar */}
        <div className="border-t bg-white/80 p-4 backdrop-blur-md dark:border-slate-800 dark:bg-slate-900/80">
          <form 
            onSubmit={handleSend}
            className="mx-auto flex max-w-4xl items-end gap-2"
          >
            <div className="relative flex flex-1 items-center">
              <textarea
                rows={1}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) {
                    e.preventDefault();
                    handleSend();
                  }
                }}
                placeholder="Ask your SAP assistant..."
                className="w-full resize-none rounded-2xl border border-slate-200 bg-white px-4 py-4 pr-12 text-sm shadow-sm transition-all focus:border-blue-500 focus:outline-none focus:ring-4 focus:ring-blue-500/10 dark:border-slate-800 dark:bg-slate-800 dark:focus:border-blue-600"
              />
              <div className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400">
                <Sparkles size={18} className={cn(loading && "animate-pulse text-blue-500")} />
              </div>
            </div>
            <button
              type="submit"
              disabled={loading || !input.trim()}
              className="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-blue-600 text-white shadow-lg shadow-blue-500/30 transition-all hover:bg-blue-700 active:scale-90 disabled:bg-slate-300 disabled:shadow-none dark:bg-blue-700 dark:hover:bg-blue-600 dark:disabled:bg-slate-800"
            >
              {loading ? (
                <div className="h-5 w-5 animate-spin rounded-full border-2 border-white border-t-transparent" />
              ) : (
                <Send size={20} />
              )}
            </button>
          </form>
          <p className="mt-2 text-center text-[10px] text-slate-400">
            SAP AI Assistant may provide inaccurate info. Verify important configuration details.
          </p>
        </div>
      </main>
    </div>
  );
}
