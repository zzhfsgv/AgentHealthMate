import Markdown from "./Markdown";
import ResultView from "./ResultView";
import type { Message, QueryResult } from "@/lib/types";

function isQueryResult(result: unknown): result is QueryResult {
  if (typeof result !== "object" || result === null) {
    return false;
  }

  const value = result as Record<string, unknown>;

  return (
    Array.isArray(value.columns) &&
    Array.isArray(value.rows) &&
    typeof value.row_count === "number" &&
    typeof value.truncated === "boolean"
  );
}

export default function MessageView({ message }: { message: Message }) {
  const failed = message.status === "failed";
  const retried = (message.attempts?.length ?? 0) > 1;

  return (
    <div className={`msg ${message.role}`}>
      <div className={`bubble ${failed ? "failed" : ""}`}>
        {message.role === "assistant" ? (
          <Markdown>{message.content}</Markdown>
        ) : (
          <p>{message.content}</p>
        )}

        {message.result && (
          isQueryResult(message.result) ? (
            <ResultView
              result={message.result}
              exportUrl={
                message.role === "assistant" && !message.id.startsWith("tmp-")
                  ? `/api/sessions/${message.session_id}/messages/${message.id}/export`
                  : undefined
              }
            />
          ) : (
            <details className="health-result" open>
              <summary>健康数据详情</summary>
              <pre>{JSON.stringify(message.result, null, 2)}</pre>
            </details>
          )
        )}

        {message.query && (
          <details>
            <summary>
              Query{retried ? ` self-corrected over ${message.attempts!.length} attempts` : ""}
            </summary>
            <pre>{message.query}</pre>
            {retried &&
              message.attempts!.map((a) => (
                <p key={a.n} className={a.error ? "error" : "ok"}>
                  #{a.n} {a.error ? `${a.stage}: ${a.error}` : "succeeded"} ({a.duration_ms} ms)
                </p>
              ))}
          </details>
        )}
      </div>
    </div>
  );
}
