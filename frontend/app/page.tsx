"use client";
import { useState } from "react";

export default function Home() {
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState("");

  const handleSubmit = async () => {
    const res = await fetch("/api/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });
    const data = await res.json();
    setResult(JSON.stringify(data, null, 2));
  };

  return (
    <main className="p-8 max-w-2xl mx-auto">
      <h1 className="text-2xl font-bold mb-4">Agent Portfolio</h1>
      <input
        className="border p-2 w-full mb-2"
        value={question}
        onChange={(e) => setQuestion(e.target.value)}
        placeholder="输入问题..."
      />
      <button
        className="bg-black text-white px-4 py-2 rounded"
        onClick={handleSubmit}
      >
        发送
      </button>
      {/* 假设你把返回值存在了 result 状态里 */}
      {result && JSON.parse(result).trace.length > 0 && (
        <div className="mt-4">
          <h3 className="font-bold mb-2">Agent 执行轨迹：</h3>
          <ul className="list-disc pl-5">
            {JSON.parse(result).trace.map((t: { node: string }, i: number) => (
              <li key={i} className="text-sm text-gray-700">
                节点 <strong>{t.node}</strong> 执行完毕
              </li>
            ))}
          </ul>
        </div>
      )}
      <pre className="mt-4 bg-gray-100 p-4 rounded text-sm overflow-auto">
        {result}
      </pre>
    </main>
  );
}
