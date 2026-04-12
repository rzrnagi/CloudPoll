import { Link } from "react-router-dom";
import Layout from "../components/Layout";

export default function NotFound() {
  return (
    <Layout>
      <div className="card center">
        <h1>Poll Not Found</h1>
        <p className="hint">This poll may have expired or the link is incorrect.</p>
        <Link to="/" className="btn-primary" style={{ marginTop: "1.2rem", display: "inline-block" }}>
          Create a New Poll
        </Link>
      </div>
    </Layout>
  );
}
