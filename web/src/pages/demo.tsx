import { useEffect, useState, type ChangeEvent, type FormEvent, type ReactNode } from 'react';

import { ArrowRight, Check, FolderKanban, Info } from 'lucide-react';
import { Link } from 'react-router-dom';

import { PageHeader } from '@/components/page-header';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select } from '@/components/ui/select';
import { Skeleton } from '@/components/ui/skeleton';
import { Textarea } from '@/components/ui/textarea';
import { api, type ProfileField } from '@/lib/api';
import { cn } from '@/lib/utils';

type FormValues = {
  fullName: string;
  email: string;
  phone: string;
  company: string;
  role: string;
  website: string;
  message: string;
};

const initialValues: FormValues = {
  fullName: '',
  email: '',
  phone: '',
  company: '',
  role: '',
  website: '',
  message: '',
};

const trackedFields: (keyof FormValues)[] = [
  'fullName',
  'email',
  'phone',
  'company',
  'role',
  'website',
  'message',
];

const extensionSteps = [
  'Click the Auto Form icon in your toolbar. Pin it from the puzzle-piece Extensions menu if it is hidden.',
  'Pick a category in the popup, then choose Scan & fill this page. The extension sends field metadata to the API.',
  'Matched fields fill from your profile and the selected category, and the request appears in Activity.',
];

const summaryKeys = ['full_name', 'email', 'phone', 'company', 'role'];

function Field({
  id,
  label,
  required = false,
  filled,
  children,
}: {
  id: string;
  label: string;
  required?: boolean;
  filled: boolean;
  children: ReactNode;
}) {
  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between gap-2">
        <Label htmlFor={id}>
          {label}
          {required && (
            <span className="ml-0.5 text-accent" aria-hidden="true">
              *
            </span>
          )}
        </Label>
        <span
          aria-hidden="true"
          className={cn(
            'flex size-4 items-center justify-center rounded-full bg-success/15 text-success transition-all duration-200',
            filled ? 'scale-100 opacity-100' : 'scale-75 opacity-0',
          )}
        >
          <Check className="size-2.5" strokeWidth={2.5} />
        </span>
      </div>
      {children}
    </div>
  );
}

export function DemoPage() {
  const [values, setValues] = useState<FormValues>(initialValues);
  const [submitted, setSubmitted] = useState(false);
  const [profileFields, setProfileFields] = useState<ProfileField[]>([]);
  const [profileLoading, setProfileLoading] = useState(true);
  const [profileError, setProfileError] = useState<string | null>(null);

  useEffect(() => {
    let ignore = false;
    api
      .profile()
      .then((response) => {
        if (!ignore) {
          setProfileFields(response.fields);
        }
      })
      .catch((err: unknown) => {
        if (!ignore) {
          setProfileError(err instanceof Error ? err.message : 'Could not load profile.');
        }
      })
      .finally(() => {
        if (!ignore) {
          setProfileLoading(false);
        }
      });

    return () => {
      ignore = true;
    };
  }, []);

  const totalFields = trackedFields.length;
  const filledCount = trackedFields.filter((key) => values[key].trim() !== '').length;
  const progress = (filledCount / totalFields) * 100;

  function setField(key: keyof FormValues) {
    return (event: ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) => {
      const nextValue = event.target.value;
      setValues((current) => ({ ...current, [key]: nextValue }));
      setSubmitted(false);
    };
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitted(true);
  }

  function handleReset() {
    setValues(initialValues);
    setSubmitted(false);
  }

  const profileValues = Object.fromEntries(profileFields.map((field) => [field.key, field.value]));
  const summaryRows = summaryKeys
    .map((key) => {
      const field = profileFields.find((item) => item.key === key);
      return field ? [field.label, field.value || 'Not set'] as const : null;
    })
    .filter((row): row is readonly [string, string] => row !== null);

  return (
    <div>
      <PageHeader
        title="Test form"
        description="Open this page with the Auto Form extension loaded, then click the toolbar icon and choose Scan & fill this page. Values come from your saved profile."
        actions={
          <Button asChild variant="outline">
            <Link to="/profile">Edit profile</Link>
          </Button>
        }
      />

      <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_320px]">
        <Card className="overflow-hidden">
          <div className="border-b border-border px-4 py-4 sm:px-5">
            <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <Badge variant="outline">Demo application</Badge>
                <p className="mt-2 text-xs text-muted-foreground">
                  Fields below are scanned by the extension and filled from your profile.
                </p>
              </div>

              <div className="min-w-[136px] rounded-lg border border-border bg-background px-3 py-2.5">
                <div className="flex items-baseline justify-between gap-3">
                  <span className="text-[10px] font-medium uppercase tracking-[0.12em] text-muted-foreground">
                    Filled
                  </span>
                  <span className="font-mono text-xs text-foreground">
                    {filledCount}/{totalFields}
                  </span>
                </div>
                <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-foreground/[0.06]">
                  <div
                    className="h-full rounded-full bg-success transition-[width] duration-500 ease-out"
                    style={{ width: `${progress}%` }}
                  />
                </div>
              </div>
            </div>
          </div>

          <form onSubmit={handleSubmit} className="p-4 sm:p-5">
            <div className="grid gap-4 sm:grid-cols-2">
              <Field
                id="full-name"
                label="Full name"
                required
                filled={values.fullName.trim() !== ''}
              >
                <Input
                  id="full-name"
                  name="fullName"
                  type="text"
                  autoComplete="name"
                  placeholder="Your full name"
                  required
                  value={values.fullName}
                  onChange={setField('fullName')}
                />
              </Field>

              <Field id="email" label="Email" required filled={values.email.trim() !== ''}>
                <Input
                  id="email"
                  name="email"
                  type="email"
                  autoComplete="email"
                  placeholder="you@example.com"
                  required
                  value={values.email}
                  onChange={setField('email')}
                />
              </Field>

              <Field id="phone" label="Phone" filled={values.phone.trim() !== ''}>
                <Input
                  id="phone"
                  name="phone"
                  type="tel"
                  autoComplete="tel"
                  placeholder="+1 555 0100"
                  value={values.phone}
                  onChange={setField('phone')}
                />
              </Field>

              <Field id="company" label="Company" filled={values.company.trim() !== ''}>
                <Input
                  id="company"
                  name="company"
                  type="text"
                  autoComplete="organization"
                  placeholder="Where you work"
                  value={values.company}
                  onChange={setField('company')}
                />
              </Field>

              <Field id="role" label="Role" filled={values.role.trim() !== ''}>
                <Select id="role" name="role" value={values.role} onChange={setField('role')}>
                  <option value="">Select a role</option>
                  <option value="Software Engineer">Software Engineer</option>
                  <option value="Data Scientist">Data Scientist</option>
                  <option value="Product Designer">Product Designer</option>
                </Select>
              </Field>

              <Field id="website" label="Website" filled={values.website.trim() !== ''}>
                <Input
                  id="website"
                  name="website"
                  type="url"
                  autoComplete="url"
                  placeholder="https://example.com"
                  value={values.website}
                  onChange={setField('website')}
                />
              </Field>

              <div className="sm:col-span-2">
                <Field id="message" label="Message" filled={values.message.trim() !== ''}>
                  <Textarea
                    id="message"
                    name="message"
                    rows={4}
                    placeholder="Why are you a good fit?"
                    value={values.message}
                    onChange={setField('message')}
                  />
                </Field>
              </div>
            </div>

            <div className="mt-5 flex flex-wrap items-center gap-2">
              <Button type="submit">Submit application</Button>
              <Button type="button" variant="ghost" onClick={handleReset}>
                Reset form
              </Button>
            </div>

            {submitted && (
              <div
                role="status"
                className="mt-4 flex items-start gap-2.5 rounded-lg border border-success/20 bg-success/10 px-3 py-2.5 text-xs text-foreground"
              >
                <Info className="mt-0.5 size-3.5 shrink-0 text-success" aria-hidden="true" />
                <span>
                  Demo only — nothing was submitted.{' '}
                  <span className="text-muted-foreground">
                    This form exists to test Auto Form.
                  </span>
                </span>
              </div>
            )}
          </form>
        </Card>

        <aside className="space-y-4">
          <Card className="p-4">
            <h2 className="text-[13px] font-semibold text-foreground">How to test</h2>
            <ol className="mt-3 space-y-3">
              {extensionSteps.map((step, index) => (
                <li key={step} className="flex gap-2.5 text-xs leading-relaxed text-muted-foreground">
                  <span className="mt-0.5 flex size-5 shrink-0 items-center justify-center rounded-full border border-border bg-background font-mono text-[10px] text-foreground">
                    {index + 1}
                  </span>
                  <span>{step}</span>
                </li>
              ))}
            </ol>
          </Card>

          <Card className="overflow-hidden">
            <div className="flex items-center justify-between border-b border-border px-4 py-3">
              <h2 className="text-[13px] font-semibold text-foreground">Profile in use</h2>
              <Badge variant="outline" className="font-mono text-[10px]">
                saved
              </Badge>
            </div>

            <div className="px-4 py-3">
              {profileLoading && (
                <div className="space-y-3">
                  {Array.from({ length: 4 }).map((_, index) => (
                    <div key={index} className="flex items-center justify-between gap-3">
                      <Skeleton className="h-3 w-20" />
                      <Skeleton className="h-3 w-28" />
                    </div>
                  ))}
                </div>
              )}

              {!profileLoading && profileError && (
                <p className="text-xs text-muted-foreground">Could not load profile. {profileError}</p>
              )}

              {!profileLoading && !profileError && (
                <dl className="space-y-2.5">
                  {summaryRows.map(([label, value]) => (
                    <div key={label} className="flex items-start justify-between gap-3 text-xs">
                      <dt className="shrink-0 text-muted-foreground">{label}</dt>
                      <dd className="truncate text-right font-medium text-foreground" title={value}>
                        {value}
                      </dd>
                    </div>
                  ))}
                </dl>
              )}
            </div>

            <div className="border-t border-border px-4 py-2.5">
              <Link
                to="/profile"
                className="inline-flex items-center gap-1 text-xs text-muted-foreground transition-colors hover:text-foreground"
              >
                Manage profile
                <ArrowRight className="size-3" aria-hidden="true" />
              </Link>
            </div>
          </Card>

          <Card className="p-4">
            <div className="flex items-center gap-2.5">
              <span className="flex size-8 items-center justify-center rounded-lg border border-border bg-background text-muted-foreground">
                <FolderKanban className="size-4" aria-hidden="true" />
              </span>
              <h2 className="text-[13px] font-semibold text-foreground">Categories</h2>
            </div>
            <p className="mt-2 text-xs leading-relaxed text-muted-foreground">
              Pick a category in the extension popup to apply purpose-specific fields before
              common profile fields. Leave it on Profile only to use common fields alone.
            </p>
            <Link
              to="/categories"
              className="mt-2.5 inline-flex items-center gap-1 text-xs text-muted-foreground transition-colors hover:text-foreground"
            >
              Manage categories
              <ArrowRight className="size-3" aria-hidden="true" />
            </Link>
          </Card>

          <div className="rounded-xl border border-border bg-card px-4 py-3 text-xs leading-relaxed text-muted-foreground">
            Every fill request is logged.{' '}
            <Link to="/activity" className="text-foreground hover:underline">
              View activity
            </Link>
          </div>
        </aside>
      </div>

      <p className="mt-6 text-xs text-muted-foreground">
        Auto Form only fills fields. It never submits this form.
      </p>
      <p className="sr-only">
        {profileValues.full_name ? `Profile loaded for ${profileValues.full_name}` : 'Profile summary'}
      </p>
    </div>
  );
}
