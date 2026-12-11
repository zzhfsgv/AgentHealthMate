"use client";

import ConnectionForm from "./ConnectionForm";
import ThemeToggle from "./ThemeToggle";
import type { ChatSession, Connection } from "@/lib/types";

interface Props {
  email: string;
  connections: Connection[];
  sessions: ChatSession[];
  activeSessionId: string | null;
  onSelectSession: (id: string) => void;
  onNewChat: (connectionId: string | null) => void;
  onDeleteSession: (id: string) => void;
  onDeleteConnection: (id: string) => void;
  onConnectionCreated: (connection: Connection) => void;
  onLogout: () => void;
}

export default function Sidebar(p: Props) {
  return (
    <aside className="sidebar">
      <h2>AgentHealthMate</h2>

      <section>
        <h3>健康分析</h3>
        <button
          className="secondary"
          onClick={() => p.onNewChat(null)}
        >
          + 新建健康分析
        </button>
      </section>

      <section>
        <h3>聊天记录</h3>
        <ul className="list">
          {p.sessions.map((s) => (
            <li
              key={s.id}
              className={s.id === p.activeSessionId ? "active" : ""}
            >
              <button
                className="link"
                onClick={() => p.onSelectSession(s.id)}
              >
                {s.title}
              </button>

              <button
                className="icon"
                aria-label="Delete chat"
                onClick={() => p.onDeleteSession(s.id)}
              >
                ×
              </button>
            </li>
          ))}

          {p.sessions.length === 0 && (
            <li className="muted">暂无聊天记录</li>
          )}
        </ul>
      </section>

      <section>
        <h3>数据库连接</h3>

        <ul className="list">
          {p.connections.map((c) => (
            <li key={c.id}>
              <button
                className="link"
                title="Start a new database chat"
                onClick={() => p.onNewChat(c.id)}
              >
                {c.name} <span className="muted">({c.db_type})</span>
              </button>

              <button
                className="icon"
                aria-label="Delete database"
                onClick={() => p.onDeleteConnection(c.id)}
              >
                ×
              </button>
            </li>
          ))}
        </ul>

        <details open={p.connections.length === 0}>
          <summary>添加数据库</summary>
          <ConnectionForm onCreated={p.onConnectionCreated} />
        </details>
      </section>

      <footer>
        <span className="muted">{p.email}</span>
        <ThemeToggle />

        <button className="secondary" onClick={p.onLogout}>
          退出登录
        </button>
      </footer>
    </aside>
  );
}
