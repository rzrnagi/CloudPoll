import { Link } from "react-router-dom";

export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <div className="app">
      <header>
        <Link to="/" className="logo">CloudPoll</Link>
      </header>
      <main>{children}</main>
    </div>
  );
}
