import {
  Cancel01Icon,
  Key01Icon,
  Link01Icon,
  Logout01Icon,
  Menu01Icon,
  UserIcon,
  UserRemove01Icon,
  ViewIcon,
  ViewOffIcon,
} from "@hugeicons/core-free-icons";
import { HugeiconsIcon } from "@hugeicons/react";
import { useEffect, useRef, useState } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import { toast } from "sonner";

import {
  changePassword,
  clearAccessToken,
  deleteAccount,
  getAccessToken,
  getCurrentUser,
} from "../lib/api";

import logoUrl from "../assets/logo.svg";
import { Spinner } from "../components/Spinner";
import { Avatar, AvatarFallback, AvatarImage } from "../components/ui/avatar";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuSub,
  DropdownMenuSubContent,
  DropdownMenuSubTrigger,
  DropdownMenuTrigger,
} from "../components/ui/dropdown-menu";
import { ErrorMessage } from "../components/ErrorMessage";
import {
  focusClass,
  inputClass,
  primaryButtonClass,
  secondaryButtonClass,
} from "../lib/classes";

const navLinkClass = ({ isActive }) =>
  [
    "inline-flex h-10 items-center px-3 text-xs font-semibold uppercase tracking-[0.15em] hover:bg-black hover:text-white focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-[#0000FF] sm:text-sm",
    isActive ? "bg-black text-white" : "text-black",
  ].join(" ");

const mobileNavLinkClass = ({ isActive }) =>
  [
    "flex h-12 items-center border-b-[3px] border-black px-3 text-sm font-semibold uppercase tracking-[0.15em] last:border-b-0 hover:bg-black hover:text-white focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-[#0000FF]",
    isActive ? "bg-black text-white" : "text-black",
  ].join(" ");

function PasswordField({
  id,
  label,
  value,
  onChange,
  autoComplete,
  minLength,
  disabled,
}) {
  const [show, setShow] = useState(false);
  return (
    <div>
      <label
        htmlFor={id}
        className="font-display text-sm uppercase leading-none"
      >
        {label}
      </label>
      <div className="relative">
        <input
          id={id}
          name={id}
          type={show ? "text" : "password"}
          required
          minLength={minLength}
          maxLength={128}
          autoComplete={autoComplete}
          value={value}
          onChange={onChange}
          disabled={disabled}
          className={`${inputClass} pr-12`}
        />
        <button
          type="button"
          disabled={disabled}
          onClick={() => setShow((visible) => !visible)}
          aria-label={`${show ? "Hide" : "Show"} ${label.toLowerCase()}`}
          aria-pressed={show}
          className={`absolute inset-y-0 right-0 flex w-11 items-center justify-center text-black hover:text-[#0000FF] disabled:cursor-not-allowed ${focusClass}`}
        >
          <HugeiconsIcon
            icon={show ? ViewOffIcon : ViewIcon}
            size={20}
            strokeWidth={2}
            aria-hidden="true"
          />
        </button>
      </div>
    </div>
  );
}

export function Header() {
  const navigate = useNavigate();
  const location = useLocation();
  const [user, setUser] = useState(null);
  const [authPending, setAuthPending] = useState(() => !!getAccessToken());
  const [menuOpen, setMenuOpen] = useState(false);
  const [deleteConfirmOpen, setDeleteConfirmOpen] = useState(false);
  const [deletingAccount, setDeletingAccount] = useState(false);
  const deleteCancelRef = useRef(null);
  const [passwordOpen, setPasswordOpen] = useState(false);
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [changingPassword, setChangingPassword] = useState(false);
  const [passwordError, setPasswordError] = useState(null);

  useEffect(() => {
    if (!getAccessToken()) {
      return;
    }
    let cancelled = false;
    getCurrentUser()
      .then((me) => {
        if (!cancelled) {
          setUser(me);
        }
      })
      .finally(() => {
        if (!cancelled) {
          setAuthPending(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [location.pathname]);

  const handleLogout = () => {
    clearAccessToken();
    setUser(null);
    navigate("/auth");
  };

  useEffect(() => {
    if (deleteConfirmOpen) {
      deleteCancelRef.current?.focus();
    }
  }, [deleteConfirmOpen]);

  const handleDeleteAccount = async () => {
    setDeletingAccount(true);
    try {
      await deleteAccount();
      clearAccessToken();
      setUser(null);
      setDeleteConfirmOpen(false);
      setMenuOpen(false);
      toast.success("Account deleted");
      navigate("/", { replace: true });
    } catch (err) {
      toast.error("Could not delete your account", {
        description: err.message,
      });
    } finally {
      setDeletingAccount(false);
    }
  };

  const openPasswordModal = () => {
    setPasswordError(null);
    setPasswordOpen(true);
  };

  const handleChangePassword = async (event) => {
    event.preventDefault();
    setPasswordError(null);

    if (newPassword !== confirmPassword) {
      setPasswordError("New passwords do not match.");
      return;
    }
    if (newPassword.length < 8) {
      setPasswordError("New password must be at least 8 characters.");
      return;
    }

    setChangingPassword(true);
    try {
      await changePassword({
        current_password: currentPassword,
        new_password: newPassword,
      });
      toast.success("Password changed", {
        description: "Use your new password next time you log in.",
      });
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      setPasswordOpen(false);
    } catch (err) {
      setPasswordError(err.message);
      toast.error("Could not change password", { description: err.message });
    } finally {
      setChangingPassword(false);
    }
  };

  useEffect(() => {
    if (!passwordOpen) {
      return;
    }
    const onKeyDown = (event) => {
      if (event.key === "Escape" && !changingPassword) {
        setPasswordOpen(false);
      }
    };
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [passwordOpen, changingPassword]);

  return (
    <header className="sticky top-0 z-50 border-b-[3px] border-black bg-white">
      <div className="mx-auto flex w-full max-w-6xl items-center justify-between gap-2 px-4 py-3 sm:gap-4 sm:px-6">
        <Link
          to="/"
          className="group inline-flex items-center gap-3 focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-[#0000FF]"
        >
          <span className="inline-flex border-[3px] border-black bg-white p-1 group-hover:bg-black">
            <img
              src={logoUrl}
              alt=""
              aria-hidden="true"
              className="size-8 group-hover:invert"
            />
          </span>
          <span
            aria-hidden="true"
            className="hidden font-display text-lg uppercase leading-none tracking-wide sm:inline"
          >
            Shortli
          </span>
          <span className="sr-only">Shortli - home</span>
        </Link>

        <div className="flex items-center gap-2 sm:gap-4">
          <nav aria-label="Primary" className="hidden items-center sm:flex">
            {user && (
              <NavLink to="/dashboard" className={navLinkClass}>
                Dashboard
              </NavLink>
            )}
            {user?.is_admin && (
              <NavLink to="/admin" className={navLinkClass}>
                Admin
              </NavLink>
            )}
          </nav>
          {user && (
            <button
              type="button"
              onClick={() => setMenuOpen((open) => !open)}
              aria-expanded={menuOpen}
              aria-controls="mobile-nav"
              aria-label={menuOpen ? "Close menu" : "Open menu"}
              className="inline-flex h-10 cursor-pointer items-center border-[3px] border-black bg-white px-3 text-black hover:bg-black hover:text-white focus-visible:outline-2 focus-visible:outline-[#0000FF] sm:hidden"
            >
              <HugeiconsIcon
                icon={menuOpen ? Cancel01Icon : Menu01Icon}
                size={20}
                strokeWidth={2}
                aria-hidden="true"
              />
            </button>
          )}
          {authPending ? (
            <span
              role="status"
              aria-label="Loading your account"
              className="inline-flex size-10 items-center justify-center border-[3px] border-black"
            >
              <Spinner size={16} />
            </span>
          ) : !user ? (
            <Link
              to="/auth"
              className="inline-flex h-10 items-center border-[3px] border-black bg-black px-3 text-xs font-semibold uppercase tracking-[0.15em] text-white hover:bg-white hover:text-black active:border-[5px] focus-visible:outline-2 focus-visible:outline-[#0000FF] sm:text-sm"
            >
              Log in
            </Link>
          ) : (
            <DropdownMenu>
              <DropdownMenuTrigger
                aria-label="Account menu"
                className="inline-flex h-10 cursor-pointer items-center gap-3 overflow-hidden px-3 focus-visible:outline-2 focus-visible:outline-[#0000FF]"
              >
                <span className="hidden max-w-32 truncate text-sm font-semibold uppercase tracking-wide sm:inline">
                  {user.username}
                </span>
                <Avatar className="size-10 rounded-none after:rounded-none after:border-transparent">
                  <AvatarImage
                    src={user.profile_pic}
                    className="rounded-none"
                  />
                  <AvatarFallback className="rounded-none bg-black text-white">
                    <HugeiconsIcon
                      icon={UserIcon}
                      size={20}
                      strokeWidth={2}
                      aria-hidden="true"
                    />
                  </AvatarFallback>
                </Avatar>
              </DropdownMenuTrigger>
              <DropdownMenuContent
                align="end"
                sideOffset={8}
                className="w-56 rounded-none border-[3px] border-black bg-white p-0 text-black shadow-none ring-0"
              >
                <DropdownMenuGroup>
                  <DropdownMenuLabel className="px-3 py-2 font-display text-sm uppercase text-black">
                    {user.username}
                  </DropdownMenuLabel>
                </DropdownMenuGroup>
                <DropdownMenuSeparator className="h-0.75 bg-black" />
                <DropdownMenuItem
                  render={<Link to="/dashboard" />}
                  className="cursor-pointer rounded-none px-3 py-2 text-sm font-semibold uppercase tracking-[0.15em] hover:bg-black hover:text-white focus:bg-black focus:text-white"
                >
                  <HugeiconsIcon
                    icon={Link01Icon}
                    size={16}
                    strokeWidth={2}
                    className="mr-2"
                  />
                  My Urls
                </DropdownMenuItem>
                <DropdownMenuSub>
                  <DropdownMenuSubTrigger className="cursor-pointer rounded-none px-3 py-2 text-sm font-semibold uppercase tracking-[0.15em] hover:bg-black hover:text-white focus:bg-black focus:text-white">
                    <HugeiconsIcon
                      icon={UserIcon}
                      size={16}
                      strokeWidth={2}
                      className="mr-2"
                    />
                    Account
                  </DropdownMenuSubTrigger>
                  <DropdownMenuSubContent
                    side="left"
                    className="w-56 rounded-none border-[3px] border-black bg-white p-0 text-black shadow-none ring-0"
                  >
                    <DropdownMenuItem
                      onClick={openPasswordModal}
                      className="cursor-pointer rounded-none px-3 py-2 text-sm font-semibold uppercase tracking-[0.15em] hover:bg-black hover:text-white focus:bg-black focus:text-white"
                    >
                      <HugeiconsIcon
                        icon={Key01Icon}
                        size={16}
                        strokeWidth={2}
                        className="mr-2"
                      />
                      <span>Change password</span>
                    </DropdownMenuItem>
                    <DropdownMenuItem
                      onClick={() => setDeleteConfirmOpen(true)}
                      className="cursor-pointer rounded-none px-3 py-2 text-sm font-semibold uppercase tracking-[0.15em] text-[#FF0000] hover:bg-[#FF0000] hover:text-white focus:bg-[#FF0000] focus:text-white"
                    >
                      <HugeiconsIcon
                        icon={UserRemove01Icon}
                        size={16}
                        strokeWidth={2}
                        className="mr-2"
                      />
                      <span>Delete account</span>
                    </DropdownMenuItem>
                  </DropdownMenuSubContent>
                </DropdownMenuSub>
                <DropdownMenuItem
                  onClick={handleLogout}
                  className="cursor-pointer rounded-none px-3 py-2 text-sm font-semibold uppercase tracking-[0.15em] text-[#FF0000] hover:bg-[#FF0000] hover:text-white focus:bg-[#FF0000] focus:text-white"
                >
                  <HugeiconsIcon
                    icon={Logout01Icon}
                    size={16}
                    strokeWidth={2}
                    className="mr-2"
                  />
                  <span>Logout</span>
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          )}
        </div>
      </div>
      {menuOpen && user && (
        <nav
          id="mobile-nav"
          aria-label="Mobile"
          className="border-t-[3px] border-black sm:hidden"
        >
          <div className="mx-auto flex w-full max-w-6xl flex-col px-4">
            <NavLink
              to="/dashboard"
              onClick={() => setMenuOpen(false)}
              className={mobileNavLinkClass}
            >
              Dashboard
            </NavLink>
            {user.is_admin && (
              <NavLink
                to="/admin"
                onClick={() => setMenuOpen(false)}
                className={mobileNavLinkClass}
              >
                Admin
              </NavLink>
            )}
            <button
              type="button"
              onClick={() => {
                setMenuOpen(false);
                openPasswordModal();
              }}
              className="flex h-12 cursor-pointer items-center border-t-[3px] border-black px-3 text-left text-sm font-semibold uppercase tracking-[0.15em] hover:bg-black hover:text-white focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-[#0000FF]"
            >
              Change password
            </button>
            <button
              type="button"
              onClick={() => {
                setMenuOpen(false);
                setDeleteConfirmOpen(true);
              }}
              className="flex h-12 cursor-pointer items-center border-t-[3px] border-black px-3 text-left text-sm font-semibold uppercase tracking-[0.15em] text-[#FF0000] hover:bg-[#FF0000] hover:text-white focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-[#0000FF]"
            >
              Delete account
            </button>
          </div>
        </nav>
      )}
      {passwordOpen && user && (
        <div
          className="fixed inset-0 z-[100] flex items-center justify-center bg-black/50 px-4"
          role="presentation"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget && !changingPassword) {
              setPasswordOpen(false);
            }
          }}
        >
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby="change-password-heading"
            className="w-full max-w-md border-[3px] border-black bg-white p-6 text-black shadow-none"
          >
            <h2
              id="change-password-heading"
              className="font-display text-2xl uppercase leading-none"
            >
              Change password
            </h2>
            <form onSubmit={handleChangePassword} className="mt-6">
              <div className="grid grid-cols-1 gap-5">
                <PasswordField
                  id="currentPassword"
                  label="Current password"
                  autoComplete="current-password"
                  value={currentPassword}
                  onChange={(event) =>
                    setCurrentPassword(event.target.value)
                  }
                  disabled={changingPassword}
                />
                <PasswordField
                  id="newPassword"
                  label="New password"
                  autoComplete="new-password"
                  minLength={8}
                  value={newPassword}
                  onChange={(event) => setNewPassword(event.target.value)}
                  disabled={changingPassword}
                />
                <PasswordField
                  id="confirmPassword"
                  label="Confirm new password"
                  autoComplete="new-password"
                  minLength={8}
                  value={confirmPassword}
                  onChange={(event) =>
                    setConfirmPassword(event.target.value)
                  }
                  disabled={changingPassword}
                />
              </div>

              <ErrorMessage className="mt-4">{passwordError}</ErrorMessage>

              <div className="mt-6 flex flex-wrap items-center justify-between gap-2">
                <button
                  type="button"
                  disabled={changingPassword}
                  onClick={() => setPasswordOpen(false)}
                  className={`${secondaryButtonClass} cursor-pointer disabled:cursor-not-allowed disabled:border-[#CCCCCC] disabled:bg-[#F5F5F5] disabled:text-black`}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={changingPassword}
                  className={`${primaryButtonClass} cursor-pointer disabled:cursor-not-allowed disabled:border-[#CCCCCC] disabled:bg-[#F5F5F5] disabled:text-black`}
                >
                  {changingPassword ? (
                    <span className="inline-flex items-center gap-2">
                      <Spinner size={14} />
                      Changing...
                    </span>
                  ) : (
                    "Change password"
                  )}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
      {deleteConfirmOpen && user && (
        <div
          className="fixed inset-0 z-[100] flex items-center justify-center bg-black/50 px-4"
          role="presentation"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget && !deletingAccount) {
              setDeleteConfirmOpen(false);
            }
          }}
        >
          <div
            role="alertdialog"
            aria-modal="true"
            aria-labelledby="delete-account-title"
            aria-describedby="delete-account-description"
            className="w-full max-w-md border-[3px] border-black bg-white p-6 text-black shadow-none"
          >
            <h2
              id="delete-account-title"
              className="font-display text-2xl uppercase leading-none"
            >
              Delete account?
            </h2>
            <p
              id="delete-account-description"
              className="mt-4 font-mono text-sm leading-relaxed"
            >
              This permanently deletes your account and all of your short urls.
              This action cannot be undone.
            </p>
            <div className="mt-6 flex flex-wrap justify-end gap-2">
              <button
                ref={deleteCancelRef}
                type="button"
                disabled={deletingAccount}
                onClick={() => setDeleteConfirmOpen(false)}
                className="inline-flex cursor-pointer items-center border-[3px] border-black bg-white px-4 py-2 text-xs font-semibold uppercase tracking-[0.15em] hover:bg-black hover:text-white focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-[#0000FF] disabled:cursor-not-allowed"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={deletingAccount}
                onClick={handleDeleteAccount}
                aria-label={`Permanently delete account ${user.username}`}
                className="inline-flex cursor-pointer items-center gap-2 border-[3px] border-black bg-[#FF0000] px-4 py-2 text-xs font-semibold uppercase tracking-[0.15em] text-white hover:bg-white hover:text-[#FF0000] focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-[#0000FF] disabled:cursor-not-allowed"
              >
                {deletingAccount && <Spinner size={14} />}
                {deletingAccount ? "Deleting..." : "Delete account"}
              </button>
            </div>
          </div>
        </div>
      )}
    </header>
  );
}
