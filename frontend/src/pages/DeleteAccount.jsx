import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowLeft, AlertTriangle, Loader2 } from "lucide-react";
import { toast } from "sonner";
import { useAuth } from "@/context/AuthContext";
import { api } from "@/lib/api";
import { logError } from "@/lib/logger";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
} from "@/components/ui/dialog";

const SUPPORT_EMAIL = "mattsossi@bsossi.com";

export default function DeleteAccount() {
  const { user, loading, logout } = useAuth();
  const navigate = useNavigate();
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [confirmText, setConfirmText] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleDelete = async () => {
    if (confirmText.trim().toUpperCase() !== "DELETE") {
      toast.error("Please type DELETE to confirm");
      return;
    }
    setSubmitting(true);
    try {
      await api.delete("/auth/account");
      try {
        await logout();
      } catch (_err) {
        // ignore — account is already gone
      }
      try {
        window.localStorage.clear();
        window.sessionStorage.clear();
      } catch (_err) {
        // storage blocked: nothing saved here anyway
      }
      toast.success("Your account and all data have been permanently deleted.");
      setConfirmOpen(false);
      // small delay so the toast is visible before redirect
      setTimeout(() => navigate("/", { replace: true }), 1200);
    } catch (err) {
      logError("Account deletion failed:", err);
      toast.error("We couldn't delete your account. Please email us.");
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen gentle-bg" data-testid="delete-account-page">
      <div className="max-w-3xl mx-auto px-5 sm:px-6 py-10 sm:py-14">
        <Link
          to="/"
          className="inline-flex items-center gap-2 text-sm text-[#2A0F5F] hover:text-[#3D1A78] mb-6"
          data-testid="delete-account-back-link"
        >
          <ArrowLeft size={14} /> Back to SA CoParents
        </Link>

        <div className="eyebrow mb-3">Account &amp; Data Deletion</div>
        <h1 className="font-serif text-3xl sm:text-4xl text-[#1A1330] mb-3 leading-tight">
          Delete your account.
        </h1>
        <p className="text-[15px] text-[#4B4567] leading-relaxed mb-8 max-w-2xl">
          You can permanently delete your SA CoParents account and every piece
          of data we hold for you at any time. There is no waiting period and
          nothing is recoverable afterwards.
        </p>

        <section className="bg-white border border-[#E5E0EE] rounded-2xl p-6 sm:p-7 mb-8">
          <h2 className="font-serif text-xl text-[#1A1330] mb-3">
            What gets deleted
          </h2>
          <ul className="text-[14px] text-[#4B4567] space-y-2 list-disc pl-5">
            <li>Your account profile (name, email, password, picture), sessions and device tokens</li>
            <li>Every assessment and its results: Self-Assessment, Co-Parenting, Educational, Medical, Mental Health, Special Needs, Safety and Parallel Parenting</li>
            <li>Your Foundation Statement, agreements, journal, goals, saved messages, checklists and court-page ticks</li>
            <li>Every Guide (AI) chat, summary, plan and preparation module</li>
            <li>Documents you sent (they stop opening for the person you sent them to), share links, invitations and your SA CoParents Align link</li>
            <li>Anything saved in this browser for the app</li>
          </ul>
          <h3 className="font-semibold text-[#1A1330] text-[14px] mt-5 mb-1.5">Shared records</h3>
          <p data-testid="delete-account-shared-note" className="text-[0.8125rem] text-[#4B4567] leading-relaxed">
            In a case or comparison you share with your co-parent or a professional, your part is removed and it shows
            &ldquo;A parent deleted their account&rdquo;. Their own information stays with them.
          </p>
          <h3 className="font-semibold text-[#1A1330] text-[14px] mt-4 mb-1.5">What we keep</h3>
          <p data-testid="delete-account-kept-note" className="text-[0.8125rem] text-[#4B4567] leading-relaxed">
            For legal record-keeping we keep health-information access logs and consent records, with your name,
            email and account replaced by an anonymous code, plus a note of the date your account was deleted.
          </p>
          <p className="text-[0.8125rem] text-[#6E6787] mt-4 italic">
            Copies someone already downloaded, and anything SA CoParents Align already saved, can&rsquo;t be recalled
            from here. Ask Align directly to delete what it holds.
          </p>
          <p data-testid="delete-account-align-note" className="text-[0.8125rem] text-[#4B4567] mt-3 font-semibold">
            Deleting your SA CoParents account does not delete a linked SA CoParents Align account. Delete that on Align.
          </p>
        </section>

        {loading ? (
          <div className="text-sm text-[#6E6787]">Loading…</div>
        ) : user ? (
          <SignedInDeleteCard
            email={user.email}
            onConfirm={() => setConfirmOpen(true)}
          />
        ) : (
          <SignedOutDeleteCard />
        )}

        <p className="text-xs text-[#6E6787] italic mt-10">
          SA CoParents &middot; 16607 Blanco #703, San Antonio, Texas 78232
          <br />
          This page is provided to satisfy Google Play and Apple App Store
          account-deletion requirements.
        </p>
      </div>

      <Dialog open={confirmOpen} onOpenChange={(v) => !submitting && setConfirmOpen(v)}>
        <DialogContent className="sm:max-w-md" data-testid="delete-account-confirm-dialog">
          <DialogHeader>
            <DialogTitle className="font-serif text-2xl text-[#1A1330] flex items-center gap-2">
              <AlertTriangle size={20} className="text-[#9A5D47]" />
              Permanently delete?
            </DialogTitle>
            <DialogDescription className="text-[14px] text-[#4B4567] pt-2">
              This action is immediate and irreversible. Type <strong>DELETE</strong> below to confirm.
            </DialogDescription>
          </DialogHeader>

          <input
            type="text"
            value={confirmText}
            onChange={(e) => setConfirmText(e.target.value)}
            placeholder="Type DELETE to confirm"
            className="w-full border border-[#E5E0EE] rounded-xl px-4 py-3 text-[15px] focus:outline-none focus:ring-2 focus:ring-[#C97B63]"
            data-testid="delete-account-confirm-input"
            disabled={submitting}
            autoFocus
          />

          <DialogFooter className="flex gap-3 mt-4">
            <Button
              variant="outline"
              onClick={() => setConfirmOpen(false)}
              disabled={submitting}
              className="rounded-full px-5"
              data-testid="delete-account-cancel-button"
            >
              Cancel
            </Button>
            <Button
              onClick={handleDelete}
              disabled={submitting || confirmText.trim().toUpperCase() !== "DELETE"}
              className="rounded-full px-5 bg-[#9A5D47] hover:bg-[#7F4B39] text-white"
              data-testid="delete-account-confirm-button"
            >
              {submitting ? (
                <>
                  <Loader2 size={14} className="animate-spin mr-2" />
                  Deleting…
                </>
              ) : (
                "Delete my account"
              )}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}

function SignedInDeleteCard({ email, onConfirm }) {
  return (
    <section
      className="bg-white border border-[#E5E0EE] rounded-2xl p-6 sm:p-7"
      data-testid="delete-account-signed-in-card"
    >
      <h2 className="font-serif text-xl text-[#1A1330] mb-2">
        You're signed in as <span className="font-semibold">{email}</span>
      </h2>
      <p className="text-[14px] text-[#4B4567] leading-relaxed mb-5">
        One tap and everything tied to this account is wiped from our servers.
        You'll be signed out and returned to the home page.
      </p>
      <Button
        onClick={onConfirm}
        className="rounded-full px-6 py-5 bg-[#9A5D47] hover:bg-[#7F4B39] text-white text-[14px]"
        data-testid="delete-account-trigger-button"
      >
        Delete my account permanently
      </Button>
    </section>
  );
}

function SignedOutDeleteCard() {
  return (
    <section
      className="bg-white border border-[#E5E0EE] rounded-2xl p-6 sm:p-7"
      data-testid="delete-account-signed-out-card"
    >
      <h2 className="font-serif text-xl text-[#1A1330] mb-2">
        You're not signed in
      </h2>
      <p className="text-[14px] text-[#4B4567] leading-relaxed mb-5">
        Choose one of the options below to delete your account.
      </p>

      <div className="space-y-4">
        <div className="border border-[#E5E0EE] rounded-xl p-5">
          <div className="text-[0.8125rem] uppercase tracking-wider text-[#6E6787] mb-2">
            Option 1 &mdash; Fastest
          </div>
          <p className="text-[14px] text-[#1A1330] mb-3">
            Sign in, then the delete button will appear here.
          </p>
          <Link
            to="/login?next=/delete-account"
            className="inline-flex items-center justify-center rounded-full px-5 py-2.5 bg-[#2A0F5F] hover:bg-[#3D1A78] text-white text-[14px]"
            data-testid="delete-account-signin-link"
          >
            Sign in to delete my account
          </Link>
        </div>

        <div className="border border-[#E5E0EE] rounded-xl p-5">
          <div className="text-[0.8125rem] uppercase tracking-wider text-[#6E6787] mb-2">
            Option 2 &mdash; Email request
          </div>
          <p className="text-[14px] text-[#1A1330] mb-1">
            If you can't sign in, email us from the address on your account:
          </p>
          <a
            href={`mailto:${SUPPORT_EMAIL}?subject=${encodeURIComponent(
              "Delete my SA CoParents account"
            )}&body=${encodeURIComponent(
              "Please delete my SA CoParents account and all associated data.\n\nAccount email: \n"
            )}`}
            className="text-[#2A0F5F] underline text-[14px]"
            data-testid="delete-account-email-link"
          >
            {SUPPORT_EMAIL}
          </a>
          <p className="text-[0.75rem] text-[#6E6787] mt-2">
            Manual requests are processed within 7 days. We'll reply once your
            data is gone.
          </p>
        </div>
      </div>
    </section>
  );
}
