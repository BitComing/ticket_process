import "./globals.css";

export const metadata = {
  title: "Multi-Agent 工单处理 Demo",
  description: "设备报障智能客服与工单闭环 demo",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="zh-CN">
      <body>{children}</body>
    </html>
  );
}
