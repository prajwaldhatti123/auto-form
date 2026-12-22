import { useEffect, useState, type FormEvent } from 'react';

import { UserPlus } from 'lucide-react';

import { ConfirmDialog } from '@/components/confirm-dialog';
import { FormError } from '@/components/form-error';
import { PageHeader } from '@/components/page-header';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Skeleton } from '@/components/ui/skeleton';
import { api, type WorkspaceDetail, type WorkspaceMember } from '@/lib/api';
import { relativeTime } from '@/lib/format';
import { useSession } from '@/lib/session';

function messageOf(error: unknown): string {
  return error instanceof Error ? error.message : 'Something went wrong. Try again.';
}

export function WorkspacePage() {
  const { account, refresh } = useSession();
  const [detail, setDetail] = useState<WorkspaceDetail | null>(null);
  const [name, setName] = useState('');
  const [username, setUsername] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [nameError, setNameError] = useState<string | null>(null);
  const [removing, setRemoving] = useState<WorkspaceMember | null>(null);

  useEffect(() => {
    let ignore = false;
    api
      .workspace()
      .then((response) => {
        if (!ignore) {
          setDetail(response);
          setName(response.name);
        }
      })
      .catch((err: unknown) => {
        if (!ignore) {
          setError(messageOf(err));
        }
      });
    return () => {
      ignore = true;
    };
  }, []);

  const isOwner = detail?.role === 'owner';
  const leaving = removing?.user_id === account?.id;

  async function handleAdd(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!username.trim() || busy) {
      return;
    }
    setBusy(true);
    setError(null);
    try {
      setDetail(await api.addMember(username.trim()));
      setUsername('');
    } catch (err) {
      setError(messageOf(err));
    } finally {
      setBusy(false);
    }
  }

  async function handleRename(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!name.trim() || busy) {
      return;
    }
    setBusy(true);
    setNameError(null);
    try {
      setDetail(await api.renameWorkspace(name.trim()));
      await refresh();
    } catch (err) {
      setNameError(messageOf(err));
    } finally {
      setBusy(false);
    }
  }

  async function handleRemove() {
    if (!removing) {
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await api.removeMember(removing.user_id);
      if (leaving) {
        await refresh();
        return;
      }
      setDetail(await api.workspace());
    } catch (err) {
      setError(messageOf(err));
    } finally {
      setRemoving(null);
      setBusy(false);
    }
  }

  return (
    <div className="max-w-3xl">
      <PageHeader
        title="Members"
        description="Everyone here can see and edit this workspace's profile, categories and files."
      />

      {!detail && !error && <Skeleton className="h-40 w-full" />}
      {!detail && <FormError message={error} />}

      {detail && (
        <div className="space-y-6">
          <div className="space-y-3">
            {isOwner && (
              <form onSubmit={handleAdd} className="flex items-end gap-2" noValidate>
                <div className="min-w-0 flex-1 space-y-1.5">
                  <Label htmlFor="member-username">Add someone by username</Label>
                  <Input
                    id="member-username"
                    value={username}
                    onChange={(event) => setUsername(event.target.value)}
                    placeholder="They need an account first"
                    autoCapitalize="none"
                    autoComplete="off"
                    spellCheck={false}
                    maxLength={32}
                  />
                </div>
                <Button type="submit" disabled={!username.trim() || busy}>
                  <UserPlus aria-hidden="true" />
                  Add
                </Button>
              </form>
            )}
            <FormError message={error} />

            <Card className="divide-y divide-border overflow-hidden">
              {detail.members.map((member) => {
                const isSelf = member.user_id === account?.id;
                return (
                  <div key={member.user_id} className="flex items-center gap-3 px-4 py-3">
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-[13px] font-medium text-foreground">
                        {member.username}
                        {isSelf && <span className="text-muted-foreground"> (you)</span>}
                      </p>
                      <p className="mt-0.5 text-xs text-muted-foreground">
                        Joined {relativeTime(member.joined_at)}
                      </p>
                    </div>
                    <Badge variant="outline">{member.role === 'owner' ? 'Owner' : 'Member'}</Badge>
                    {member.role !== 'owner' && (isOwner || isSelf) && (
                      <Button
                        type="button"
                        variant="ghost"
                        size="sm"
                        onClick={() => setRemoving(member)}
                        className="hover:text-destructive"
                      >
                        {isSelf ? 'Leave' : 'Remove'}
                      </Button>
                    )}
                  </div>
                );
              })}
            </Card>
          </div>

          {isOwner && (
            <form onSubmit={handleRename} className="space-y-3" noValidate>
              <div className="flex items-end gap-2">
                <div className="min-w-0 flex-1 space-y-1.5">
                  <Label htmlFor="workspace-name">Workspace name</Label>
                  <Input
                    id="workspace-name"
                    value={name}
                    onChange={(event) => setName(event.target.value)}
                    maxLength={60}
                  />
                </div>
                <Button
                  type="submit"
                  variant="outline"
                  disabled={!name.trim() || name.trim() === detail.name || busy}
                >
                  Rename
                </Button>
              </div>
              <FormError message={nameError} />
            </form>
          )}
        </div>
      )}

      <ConfirmDialog
        open={Boolean(removing)}
        onClose={() => {
          if (!busy) {
            setRemoving(null);
          }
        }}
        onConfirm={handleRemove}
        title={leaving ? 'Leave workspace' : 'Remove member'}
        description={
          leaving
            ? 'You will lose access to this workspace until its owner adds you again.'
            : `${removing?.username ?? ''} will lose access to this workspace. What they added stays.`
        }
        confirmLabel={leaving ? 'Leave' : 'Remove'}
        busy={busy}
      />
    </div>
  );
}
