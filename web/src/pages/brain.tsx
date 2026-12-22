import { useRef, type KeyboardEvent } from 'react';

import { useSearchParams } from 'react-router-dom';

import { DocumentsTab } from '@/components/brain/documents-tab';
import { FactsTab } from '@/components/brain/facts-tab';
import { PastAnswersTab } from '@/components/brain/past-answers-tab';
import { StandingAnswersTab } from '@/components/brain/standing-answers-tab';
import { WritingNotesTab } from '@/components/brain/writing-notes-tab';
import { PageHeader } from '@/components/page-header';
import { cn } from '@/lib/utils';

const tabs = [
  { id: 'documents', label: 'Documents' },
  { id: 'facts', label: 'Facts' },
  { id: 'standing', label: 'Standing answers' },
  { id: 'past', label: 'Past answers' },
  { id: 'notes', label: 'Writing notes' },
] as const;

type TabId = (typeof tabs)[number]['id'];

function isTab(value: string | null): value is TabId {
  return tabs.some((tab) => tab.id === value);
}

export function BrainPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const requested = searchParams.get('tab');
  const active: TabId = isTab(requested) ? requested : 'documents';
  const buttons = useRef<(HTMLButtonElement | null)[]>([]);

  function choose(id: TabId) {
    const next = new URLSearchParams(searchParams);
    next.set('tab', id);
    setSearchParams(next, { replace: true });
  }

  // Arrow keys move between tabs, as screen reader users expect from a tab list.
  function handleKey(event: KeyboardEvent<HTMLDivElement>) {
    const index = tabs.findIndex((tab) => tab.id === active);
    let next = -1;
    if (event.key === 'ArrowRight') next = (index + 1) % tabs.length;
    if (event.key === 'ArrowLeft') next = (index - 1 + tabs.length) % tabs.length;
    if (event.key === 'Home') next = 0;
    if (event.key === 'End') next = tabs.length - 1;
    const tab = tabs[next];
    if (tab) {
      event.preventDefault();
      choose(tab.id);
      buttons.current[next]?.focus();
    }
  }

  return (
    <div>
      <PageHeader
        title="Brain"
        description="Everything Auto Form knows about you: your documents, the facts found in them, your own answers to declaration questions, and what you sent before."
        filters={
          <div
            role="tablist"
            aria-label="Brain sections"
            onKeyDown={handleKey}
            className="-mx-1 flex max-w-full gap-0.5 overflow-x-auto px-1 pb-0.5"
          >
            {tabs.map((tab, index) => (
              <button
                key={tab.id}
                ref={(element) => {
                  buttons.current[index] = element;
                }}
                type="button"
                role="tab"
                id={`brain-tab-${tab.id}`}
                aria-selected={active === tab.id}
                aria-controls="brain-panel"
                tabIndex={active === tab.id ? 0 : -1}
                onClick={() => choose(tab.id)}
                className={cn(
                  'shrink-0 cursor-pointer rounded-md px-3 py-1.5 text-[13px] font-medium outline-none transition-colors focus-visible:ring-2 focus-visible:ring-ring/50',
                  active === tab.id
                    ? 'bg-secondary text-foreground'
                    : 'text-muted-foreground hover:bg-foreground/[0.04] hover:text-foreground',
                )}
              >
                {tab.label}
              </button>
            ))}
          </div>
        }
      />

      <div id="brain-panel" role="tabpanel" aria-labelledby={`brain-tab-${active}`}>
        {active === 'documents' && <DocumentsTab />}
        {active === 'facts' && <FactsTab />}
        {active === 'standing' && <StandingAnswersTab />}
        {active === 'past' && <PastAnswersTab />}
        {active === 'notes' && <WritingNotesTab />}
      </div>
    </div>
  );
}
