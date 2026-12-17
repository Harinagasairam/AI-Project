import React from "react";
import { useEffect, useState } from "react";
import "./App.css";

const API = "http://127.0.0.1:8000";

async function request(path, options = {}) {
  const response = await fetch(`${API}${path}`, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || "Request failed");
  return data;
}

export default function App() {
  const [backend, setBackend] = useState("Checking...");
  const [customers, setCustomers] = useState([]);
  const [orders, setOrders] = useState([]);
  const [approvals, setApprovals] = useState([]);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [customerId, setCustomerId] = useState("");
  const [product, setProduct] = useState("");
  const [message, setMessage] = useState("");
  const [chatInput, setChatInput] = useState("");
  const [chatReply, setChatReply] = useState("");
  const [toolCalls, setToolCalls] = useState([]);
  const [chatLoading, setChatLoading] = useState(false);

  async function refresh() {
    try {
      const [health, customerData, orderData, approvalData] = await Promise.all([
        request("/health"),
        request("/customers"),
        request("/orders"),
        request("/approvals")
      ]);
      setBackend(health.status === "healthy" ? "Connected" : "Unavailable");
      setCustomers(customerData);
      setOrders(orderData);
      setApprovals(approvalData);
    } catch (error) {
      setBackend("Disconnected");
      setMessage(error.message);
    }
  }

  useEffect(() => {
    refresh();
  }, []);

  async function addCustomer(event) {
    event.preventDefault();
    setMessage("");
    try {
      await request("/customers", {
        method: "POST",
        body: JSON.stringify({ name, email })
      });
      setName("");
      setEmail("");
      setMessage("Customer added successfully.");
      await refresh();
    } catch (error) {
      setMessage(error.message);
    }
  }

  async function addOrder(event) {
    event.preventDefault();
    setMessage("");
    try {
      await request("/orders", {
        method: "POST",
        body: JSON.stringify({
          customer_id: Number(customerId),
          product,
          status: "Pending"
        })
      });
      setCustomerId("");
      setProduct("");
      setMessage("Order added successfully.");
      await refresh();
    } catch (error) {
      setMessage(error.message);
    }
  }

  async function sendChat(event) {
    event.preventDefault();
    if (!chatInput.trim()) return;
    setChatLoading(true);
    setChatReply("");
    setToolCalls([]);
    try {
      const data = await request("/chat", {
        method: "POST",
        body: JSON.stringify({ message: chatInput })
      });
      setChatReply(data.reply);
      setToolCalls(data.tool_calls || []);
      await refresh();
    } catch (error) {
      setChatReply(error.message);
    } finally {
      setChatLoading(false);
    }
  }

  async function decideApproval(id, decision) {
    try {
      const result = await request(`/approvals/${id}`, {
        method: "POST",
        body: JSON.stringify({ decision })
      });
      setMessage(result.message);
      await refresh();
    } catch (error) {
      setMessage(error.message);
    }
  }

  const pendingOrders = orders.filter(o => o.status.toLowerCase() === "pending");
  const pendingApprovals = approvals.filter(a => a.status === "Pending");

  return (
    <div className="app-shell">
      <header className="topbar">
        <div>
          <p className="eyebrow">AI OPERATIONS WORKSPACE</p>
          <h1>Enterprise AI Task Assistant</h1>
          <p className="subtitle">Customer operations, AI assistance and human review.</p>
        </div>
        <div className={`connection ${backend === "Connected" ? "online" : "offline"}`}>
          <span className="dot" /> Backend: {backend}
        </div>
      </header>

      <main className="content">
        {message && <div className="notice">{message}</div>}

        <section className="stats-grid">
          <div className="stat-card"><span>Total customers</span><strong>{customers.length}</strong></div>
          <div className="stat-card"><span>Total orders</span><strong>{orders.length}</strong></div>
          <div className="stat-card"><span>Pending orders</span><strong>{pendingOrders.length}</strong></div>
          <div className="stat-card"><span>Awaiting approval</span><strong>{pendingApprovals.length}</strong></div>
        </section>

        <section className="panel">
          <div className="section-heading">
            <div><p className="eyebrow">AI ASSISTANT</p><h2>Ask your enterprise assistant</h2></div>
            <span className="tag">LLM tool calling</span>
          </div>
          <p className="helper">Try: “Find customer Hari and check his pending orders.” Or: “Prepare a follow-up email for order 1.”</p>
          <form className="chat-form" onSubmit={sendChat}>
            <textarea value={chatInput} onChange={e => setChatInput(e.target.value)}
              placeholder="Enter a task in natural language..." rows="3" />
            <button disabled={chatLoading || !chatInput.trim()}>{chatLoading ? "Thinking..." : "Send request"}</button>
          </form>
          {chatReply && <div className="assistant-reply"><h3>Assistant response</h3><p>{chatReply}</p></div>}
          {toolCalls.length > 0 && <details className="tool-details">
            <summary>View execution / tool log ({toolCalls.length})</summary>
            <pre>{JSON.stringify(toolCalls, null, 2)}</pre>
          </details>}
        </section>

        <div className="two-columns">
          <section className="panel">
            <p className="eyebrow">CUSTOMER MANAGEMENT</p>
            <h2>Add customer</h2>
            <form className="stack-form" onSubmit={addCustomer}>
              <label>Name<input value={name} onChange={e => setName(e.target.value)} required placeholder="Customer name" /></label>
              <label>Email<input type="email" value={email} onChange={e => setEmail(e.target.value)} required placeholder="name@example.com" /></label>
              <button>Add customer</button>
            </form>
          </section>
          <section className="panel">
            <p className="eyebrow">ORDER MANAGEMENT</p>
            <h2>Add order</h2>
            <form className="stack-form" onSubmit={addOrder}>
              <label>Customer
                <select value={customerId} onChange={e => setCustomerId(e.target.value)} required>
                  <option value="">Select a customer</option>
                  {customers.map(c => <option key={c.id} value={c.id}>{c.name} (ID: {c.id})</option>)}
                </select>
              </label>
              <label>Product<input value={product} onChange={e => setProduct(e.target.value)} required placeholder="Product name" /></label>
              <button>Add pending order</button>
            </form>
          </section>
        </div>

        <section className="panel">
          <div className="section-heading"><div><p className="eyebrow">DIRECTORY</p><h2>Customers</h2></div><button className="secondary" onClick={refresh}>Refresh data</button></div>
          <div className="table-wrap"><table>
            <thead><tr><th>ID</th><th>Name</th><th>Email</th></tr></thead>
            <tbody>{customers.map(c => <tr key={c.id}><td>{c.id}</td><td>{c.name}</td><td>{c.email}</td></tr>)}</tbody>
          </table>{customers.length === 0 && <p className="empty">No customers yet.</p>}</div>
        </section>

        <section className="panel">
          <p className="eyebrow">ORDER TRACKING</p><h2>Orders</h2>
          <div className="table-wrap"><table>
            <thead><tr><th>Order ID</th><th>Customer ID</th><th>Product</th><th>Status</th></tr></thead>
            <tbody>{orders.map(o => <tr key={o.id}><td>{o.id}</td><td>{o.customer_id}</td><td>{o.product}</td><td><span className={`status-pill ${o.status.toLowerCase()}`}>{o.status}</span></td></tr>)}</tbody>
          </table>{orders.length === 0 && <p className="empty">No orders yet.</p>}</div>
        </section>

        <section className="panel">
          <p className="eyebrow">HUMAN-IN-THE-LOOP</p><h2>Email draft approvals</h2>
          <p className="helper">Approving or rejecting here records the decision only. This demo does not send emails.</p>
          {approvals.length === 0 && <p className="empty">No drafts awaiting review.</p>}
          <div className="approval-list">
            {approvals.map(a => <article className="approval-card" key={a.id}>
              <div className="approval-top"><strong>Draft #{a.id}</strong><span className={`status-pill ${a.status.toLowerCase()}`}>{a.status}</span></div>
              <p><b>To:</b> {a.recipient}</p><p><b>Subject:</b> {a.subject}</p>
              <pre>{a.body}</pre>
              {a.status === "Pending" && <div className="actions">
                <button onClick={() => decideApproval(a.id, "approved")}>Approve draft</button>
                <button className="danger" onClick={() => decideApproval(a.id, "rejected")}>Reject draft</button>
              </div>}
            </article>)}
          </div>
        </section>
      </main>
      <footer>Enterprise AI Task Assistant · Learning project · Human review enabled</footer>
    </div>
  );
}
