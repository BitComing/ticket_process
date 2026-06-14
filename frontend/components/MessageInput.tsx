import { FormEvent, useState } from "react";

export function MessageInput({ disabled, onSend }: { disabled: boolean; onSend: (message: string) => void }) {
  const [value, setValue] = useState("");

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const message = value.trim();
    if (!message) {
      return;
    }
    onSend(message);
    setValue("");
  }

  return (
    <form className="input-row" onSubmit={handleSubmit}>
      <input
        disabled={disabled}
        onChange={(event) => setValue(event.target.value)}
        placeholder="例如：3 楼前台打印机一直卡纸，急着用。"
        value={value}
      />
      <button disabled={disabled} type="submit">
        发送
      </button>
    </form>
  );
}
