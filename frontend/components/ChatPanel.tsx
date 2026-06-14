import { MessageInput } from "./MessageInput";
import { MessageList } from "./MessageList";

type Message = {
  role: "user" | "assistant";
  content: string;
};

export function ChatPanel({ disabled, messages, onSend }: { disabled: boolean; messages: Message[]; onSend: (message: string) => void }) {
  return (
    <section className="card chat-panel">
      <MessageList messages={messages} />
      <MessageInput disabled={disabled} onSend={onSend} />
    </section>
  );
}
