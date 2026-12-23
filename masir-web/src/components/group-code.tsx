"use client";

import { KeyRound, Plus } from "lucide-react";
import { useTranslations } from "next-intl";
import { createContext, useContext, useState, type ReactNode } from "react";
import { createStudyGroup, renewGroupCode } from "@/lib/mutations";
import { ActionButton, ActionForm, SubmitButton } from "./action-form";
import { TextField } from "./form-field";

type Invitation = { id: string; code: string };
const Created = createContext<{
  invitation?: Invitation;
  show: (issued?: Invitation) => void;
  retire: (group: string) => void;
} | null>(null);

/** The creation form and the group cards share one page, including after refresh(). */
export function GroupCodes({ organizers, children }: { organizers: string[]; children: ReactNode }) {
  const [current, show] = useState<Invitation>();
  const retire = (group: string) => show((old) => old?.id === group ? undefined : old);
  const invitation = current && organizers.includes(current.id) ? current : undefined;
  return <Created.Provider value={{ invitation, show, retire }}>{children}</Created.Provider>;
}

function useCreatedCode() {
  const context = useContext(Created);
  if (!context) throw new Error("Group code controls need GroupCodes");
  return context;
}

function Code({ value }: { value: string }) {
  const t = useTranslations("study");
  return (
    <div className="grid gap-2" aria-live="polite">
      <p className="text-sm">{t("codeOnce")}</p>
      <code dir="ltr" className="justify-self-start rounded-field border border-line px-3 py-2 text-sm">
        {value}
      </code>
    </div>
  );
}

export function NewStudyGroup() {
  const t = useTranslations("study");
  const { invitation, show } = useCreatedCode();
  return (
    <div className="grid gap-4">
      <ActionForm action={createStudyGroup} success={t("made")} reset onSuccess={({ data }) => show(data)} className="grid gap-3">
        <TextField name="name" label={t("name")} required minLength={2} maxLength={80} />
        <SubmitButton className="justify-self-start"><Plus aria-hidden /> {t("make")}</SubmitButton>
      </ActionForm>
      {invitation ? <Code value={invitation.code} /> : null}
    </div>
  );
}

/** Only the organiser: a new code ends the old one. */
export function RenewCode({ group }: { group: string }) {
  const t = useTranslations("study");
  const [code, setCode] = useState<string>();
  const { retire } = useCreatedCode();
  const replace = async (form: FormData) => {
    const result = await renewGroupCode(form);
    if (result.ok) {
      retire(group);
      setCode(result.data?.id === group ? result.data.code : undefined);
    }
    return result;
  };
  return (
    <div className="grid justify-items-start gap-3">
      <ActionButton action={replace} fields={{ group_id: group }} variant="outline" size="sm"
        confirm={{ title: t("newCode"), description: t("renewBody"), label: t("newCode") }}>
        <KeyRound aria-hidden /> {t("newCode")}
      </ActionButton>
      {code ? <Code value={code} /> : null}
    </div>
  );
}
