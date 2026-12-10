import { Tick02Icon, ViewIcon, ViewOffIcon } from "@hugeicons/core-free-icons";
import { HugeiconsIcon } from "@hugeicons/react";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import { ErrorMessage } from "../components/ErrorMessage";
import { Spinner } from "../components/Spinner";
import {
  getAccessToken,
  getCurrentUser,
  login,
  register,
  saveAccessToken,
} from "../lib/api";
import { focusClass, primaryButtonClass, inputClass } from "../lib/classes";

const Auth = () => {
  const navigate = useNavigate();
  const [mode, setMode] = useState("login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [agreedToTerms, setAgreedToTerms] = useState(false);
  const [error, setError] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  // Already signed in (valid token): /auth is not a page for them.
  useEffect(() => {
    if (!getAccessToken()) {
      return;
    }
    let cancelled = false;
    getCurrentUser().then((me) => {
      if (!cancelled && me) {
        navigate("/dashboard", { replace: true });
      }
    });
    return () => {
      cancelled = true;
    };
  }, [navigate]);

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError(null);
    if (mode === "signup" && password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }
    if (mode === "signup" && !agreedToTerms) {
      setError("Please agree to the terms and conditions.");
      return;
    }
    setSubmitting(true);
    try {
      if (mode === "signup") {
        await register({ username, password });
      }
      const data = await login({ username, password });
      saveAccessToken(data.access_token);
      navigate("/dashboard", { replace: true });
    } catch (err) {
      if (
        mode === "signup" &&
        err.message === "Incorrect username or password"
      ) {
        setMode("login");
        setError("Account created. Please log in.");
      } else {
        setError(err.message);
      }
    } finally {
      setSubmitting(false);
    }
  };

  const switchMode = (next) => {
    setMode(next);
    setConfirmPassword("");
    setAgreedToTerms(false);
    setShowPassword(false);
    setShowConfirmPassword(false);
    setError(null);
  };

  return (
    <section className="mx-auto max-w-md py-16">
      <h1 className="mt-3 font-display text-5xl text-center uppercase leading-[1.05]">
        {mode === "login" ? "Log in." : "Sign up."}
      </h1>
      <p className="mt-3 text-center font-mono text-sm">
        {mode === "login" ? (
          <>
            New to Shortli?{" "}
            <button
              type="button"
              onClick={() => switchMode("signup")}
              className={`cursor-pointer font-bold text-[#0000FF] underline decoration-[3px] underline-offset-4 ${focusClass}`}
            >
              Sign up free
            </button>{" "}
            and start shortening urls.
          </>
        ) : (
          "Create your free account to turn long urls into short, shareable links."
        )}
      </p>

      <div className="mt-8 grid grid-cols-2 border-[3px] border-black">
        <button
          type="button"
          onClick={() => switchMode("login")}
          aria-pressed={mode === "login"}
          className={`px-4 py-3 cursor-pointer text-sm font-semibold uppercase tracking-[0.15em] ${focusClass} ${
            mode === "login"
              ? "bg-black text-white"
              : "bg-white text-black hover:bg-black hover:text-white"
          }`}
        >
          Log in
        </button>
        <button
          type="button"
          onClick={() => switchMode("signup")}
          aria-pressed={mode === "signup"}
          className={`border-l-[3px] border-black px-4 py-3 cursor-pointer text-sm font-semibold uppercase tracking-[0.15em] ${focusClass} ${
            mode === "signup"
              ? "bg-black text-white"
              : "bg-white text-black hover:bg-black hover:text-white"
          }`}
        >
          Sign up
        </button>
      </div>

      <form
        onSubmit={handleSubmit}
        className="mt-6 border-[3px] border-black bg-white p-6"
      >
        <ErrorMessage className="mb-6">{error}</ErrorMessage>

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
          <div className="relative">
            <input
              id="password"
              name="password"
              type={showPassword ? "text" : "password"}
              autoComplete={
                mode === "signup" ? "new-password" : "current-password"
              }
              required
              minLength={8}
              maxLength={128}
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              className={`${inputClass} pr-12`}
            />
            <button
              type="button"
              disabled={submitting}
              onClick={() => setShowPassword((visible) => !visible)}
              aria-label={showPassword ? "Hide password" : "Show password"}
              aria-pressed={showPassword}
              className={`absolute inset-y-0 right-0 flex w-11 items-center justify-center text-black hover:text-[#0000FF] focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-[#0000FF] disabled:cursor-not-allowed ${focusClass}`}
            >
              <HugeiconsIcon
                icon={showPassword ? ViewOffIcon : ViewIcon}
                size={20}
                strokeWidth={2}
                aria-hidden="true"
              />
            </button>
          </div>
          {mode === "signup" && (
            <p className="mt-2 font-mono text-xs">
              8 to 128 characters. Username: 3 to 20 characters.
            </p>
          )}
        </div>

        {mode === "signup" && (
          <div className="mt-6">
            <label
              htmlFor="confirmPassword"
              className="font-display text-sm uppercase leading-none"
            >
              Confirm password
            </label>
            <div className="relative">
              <input
                id="confirmPassword"
                name="confirmPassword"
                type={showConfirmPassword ? "text" : "password"}
                autoComplete="new-password"
                required
                minLength={8}
                maxLength={128}
                value={confirmPassword}
                onChange={(event) => setConfirmPassword(event.target.value)}
                className={`${inputClass} pr-12`}
              />
              <button
                type="button"
                disabled={submitting}
                onClick={() => setShowConfirmPassword((visible) => !visible)}
                aria-label={
                  showConfirmPassword ? "Hide password" : "Show password"
                }
                aria-pressed={showConfirmPassword}
                className={`absolute inset-y-0 right-0 flex w-11 items-center justify-center text-black hover:text-[#0000FF] focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-[#0000FF] disabled:cursor-not-allowed ${focusClass}`}
              >
                <HugeiconsIcon
                  icon={showConfirmPassword ? ViewOffIcon : ViewIcon}
                  size={20}
                  strokeWidth={2}
                  aria-hidden="true"
                />
              </button>
            </div>
          </div>
        )}

        {mode === "signup" && (
          <div className="mt-6">
            <label
              htmlFor="agreeTerms"
              className="flex cursor-pointer items-start gap-3"
            >
              <span className="relative inline-flex shrink-0">
                <input
                  id="agreeTerms"
                  name="agreeTerms"
                  type="checkbox"
                  required
                  disabled={submitting}
                  checked={agreedToTerms}
                  onChange={(event) => setAgreedToTerms(event.target.checked)}
                  className="size-5 cursor-pointer appearance-none border-[3px] border-black bg-white checked:bg-black focus:border-[5px] focus:outline-none disabled:cursor-not-allowed"
                />
                {agreedToTerms && (
                  <HugeiconsIcon
                    icon={Tick02Icon}
                    size={14}
                    strokeWidth={3}
                    aria-hidden="true"
                    className="pointer-events-none absolute inset-0 m-auto text-white"
                  />
                )}
              </span>
              <span className="text-sm leading-relaxed">
                I agree to the terms and conditions.
              </span>
            </label>
          </div>
        )}

        <button
          type="submit"
          disabled={submitting}
          className={`${primaryButtonClass} cursor-pointer mt-8 w-full disabled:cursor-not-allowed disabled:border-[#CCCCCC] disabled:bg-[#F5F5F5] disabled:text-black`}
        >
          {submitting ? (
            <span className="inline-flex items-center gap-2">
              <Spinner size={14} />
              {mode === "signup" ? "Creating account..." : "Checking..."}
            </span>
          ) : mode === "signup" ? (
            "Create account"
          ) : (
            "Log in"
          )}
        </button>
      </form>
    </section>
  );
};

export default Auth;
