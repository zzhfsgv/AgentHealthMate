"use client";

import { FormEvent, useEffect, useRef, useState } from "react";
import MessageView from "./MessageView";
import type { Message } from "@/lib/types";

interface Props {
  messages: Message[];
  progress: string | null;
  busy: boolean;
  disabled: boolean;
  error: string | null;
  onSend: (question: string) => void;
  onStop: () => void;
}

export default function ChatWindow({
  messages,
  progress,
  busy,
  disabled,
  error,
  onSend,
  onStop,
}: Props) {
  const [input, setInput] = useState("");
  const bottom = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottom.current?.scrollIntoView({
      behavior: "smooth",
      block: "end",
    });
  }, [messages, progress]);

  function submit(e: FormEvent) {
    e.preventDefault();

    const question = input.trim();

    if (!question || busy || disabled) return;

    setInput("");
    onSend(question);
  }

  return (
    <section className="chat">
      <div className="messages">
        <div className="messages-inner">
          {messages.length === 0 && !disabled && (
            <p className="muted center">
              你好！可以直接询问你的睡眠、体重、运动和心率情况。
            </p>
          )}

          {messages.map((m) => (
            <MessageView key={m.id} message={m} />
          ))}

          {busy && (
            <div className="msg assistant">
              <div className="bubble skeleton">
                <span className="spinner" />{" "}
                {progress ?? "正在思考..."}
              </div>
            </div>
          )}

          {error && (
            <p className="error center" role="alert">
              {error}
            </p>
          )}

          <div ref={bottom} />
        </div>
      </div>

      <form onSubmit={submit} className="composer">
        <div className="composer-inner">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="例如：分析我最近的睡眠情况..."
            maxLength={2000}
            disabled={disabled || busy}
          />

          {busy ? (
            <button
              type="button"
              className="secondary"
              onClick={onStop}
            >
              停止
            </button>
          ) : (
            <button disabled={disabled || !input.trim()}>
              发送
            </button>
          )}
        </div>
      </form>
    </section>
  );
}
