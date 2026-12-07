import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { login, saveAccessToken } from "../lib/api";
import { primaryButtonClass } from "../lib/classes";

const inputClass =
  "mt-1 w-full border-[3px] border-black bg-[#F0F0F0] px-3 py-2.5 font-mono text-[15px] text-black outline-none hover:bg-[#E8E8E8] focus:border-[5px] focus:bg-white";

const Auth = () => {
  const navigate = useNavigate();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const data = await login({ username, password });
      saveAccessToken(data.access_token);
      navigate("/dashboard", { replace: true });
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <section className="mx-auto max-w-md py-16">
      <p className="font-mono text-sm uppercase tracking-[0.2em]">Account</p>
      <h1 className="mt-3 font-display text-5xl uppercase leading-[1.05]">
        Log in.
      </h1>

      <form
        onSubmit={handleSubmit}
        className="mt-10 border-[3px] border-black bg-white p-6"
      >
        {error && (
          <p
            role="alert"
            className="mb-6 border-[3px] border-[#FF0000] px-4 py-3 font-mono text-sm text-[#FF0000]"
          >
            {error}
          </p>
        )}

        <div>
          <label
            htmlFor="username"
            className="font-display text-sm uppercase leading-none"
          >
            Username
          </label>
          <input
            id="username"
            name="username"
            type="text"
            autoComplete="username"
            required
            minLength={3}
            maxLength={20}
            value={username}
            onChange={(event) => setUsername(event.target.value)}
            className={inputClass}
          />
        </div>

        <div className="mt-6">
          <label
            htmlFor="password"
            className="font-display text-sm uppercase leading-none"
          >
            Password
          </label>
          <input
            id="password"
            name="password"
            type="password"
            autoComplete="current-password"
            required
            minLength={8}
            maxLength={128}
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            className={inputClass}
          />
        </div>

        <button
          type="submit"
          disabled={submitting}
          className={`${primaryButtonClass} mt-8 w-full disabled:cursor-not-allowed disabled:border-[#CCCCCC] disabled:bg-[#F5F5F5] disabled:text-black`}
        >
          {submitting ? "Checking..." : "Log in"}
        </button>
      </form>
    </section>
  );
};

export default Auth;
