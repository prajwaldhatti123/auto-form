import { createContext, useContext, type ReactNode } from 'react';

import { createPortal } from 'react-dom';

const PageHeaderSlotContext = createContext<HTMLElement | null>(null);

export function PageHeaderSlotProvider({
  slot,
  children,
}: {
  slot: HTMLElement | null;
  children: ReactNode;
}) {
  return (
    <PageHeaderSlotContext.Provider value={slot}>{children}</PageHeaderSlotContext.Provider>
  );
}

export function PageHeaderPortal({ children }: { children: ReactNode }) {
  const slot = useContext(PageHeaderSlotContext);

  if (!slot) {
    return null;
  }

  return createPortal(children, slot);
}
