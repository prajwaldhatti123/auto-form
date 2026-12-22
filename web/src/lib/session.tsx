import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';

import { useNavigate } from 'react-router-dom';

import {
  ApiError,
  LOGGED_OUT_EVENT,
  api,
  setApiWorkspace,
  type Account,
  type Workspace,
} from '@/lib/api';

// Kept per tab, so two tabs can work in different workspaces.
const WORKSPACE_KEY = 'auto-form-workspace';

type Session = {
  account: Account | null;
  workspace: Workspace | null;
  loading: boolean;
  /** Use an account returned by login or signup. */
  signIn: (account: Account) => void;
  enterWorkspace: (id: string) => void;
  /** Go back to the workspace chooser. */
  leaveWorkspace: () => void;
  logout: () => Promise<void>;
  /** Reload the account, after workspaces were renamed or left. */
  refresh: () => Promise<void>;
};

const SessionContext = createContext<Session | null>(null);

export function SessionProvider({ children }: { children: ReactNode }) {
  const navigate = useNavigate();
  const [account, setAccount] = useState<Account | null>(null);
  const [workspaceId, setWorkspaceId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const selectWorkspace = useCallback((id: string | null) => {
    if (id) {
      sessionStorage.setItem(WORKSPACE_KEY, id);
    } else {
      sessionStorage.removeItem(WORKSPACE_KEY);
    }
    setApiWorkspace(id);
    setWorkspaceId(id);
  }, []);

  const applyAccount = useCallback(
    (next: Account) => {
      const remembered = sessionStorage.getItem(WORKSPACE_KEY);
      const { workspaces } = next;
      if (workspaces.length === 1) {
        selectWorkspace(workspaces[0].id);
      } else {
        selectWorkspace(workspaces.find((item) => item.id === remembered)?.id ?? null);
      }
      setAccount(next);
    },
    [selectWorkspace],
  );

  const clear = useCallback(() => {
    selectWorkspace(null);
    setAccount(null);
  }, [selectWorkspace]);

  const refresh = useCallback(async () => {
    try {
      applyAccount(await api.me());
    } catch (error) {
      // Stay put if the server is merely unreachable for a moment.
      if (error instanceof ApiError && error.status === 401) {
        clear();
      }
    }
  }, [applyAccount, clear]);

  useEffect(() => {
    void refresh().finally(() => setLoading(false));
  }, [refresh]);

  useEffect(() => {
    window.addEventListener(LOGGED_OUT_EVENT, clear);
    return () => window.removeEventListener(LOGGED_OUT_EVENT, clear);
  }, [clear]);

  const session = useMemo<Session>(
    () => ({
      account,
      workspace: account?.workspaces.find((item) => item.id === workspaceId) ?? null,
      loading,
      signIn: applyAccount,
      enterWorkspace: selectWorkspace,
      leaveWorkspace: () => {
        selectWorkspace(null);
        navigate('/');
        // Someone may have added this account to another workspace meanwhile.
        void refresh();
      },
      logout: async () => {
        await api.logout();
        clear();
        navigate('/');
      },
      refresh,
    }),
    [account, workspaceId, loading, applyAccount, selectWorkspace, navigate, refresh, clear],
  );

  return <SessionContext.Provider value={session}>{children}</SessionContext.Provider>;
}

export function useSession(): Session {
  const session = useContext(SessionContext);
  if (!session) {
    throw new Error('useSession must be used inside SessionProvider');
  }
  return session;
}
