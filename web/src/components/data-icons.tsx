import {
  Activity,
  ClipboardCheck,
  File,
  FileSpreadsheet,
  FileText,
  FolderKanban,
  Trash2,
  Upload,
  UserRound,
  type LucideIcon,
} from 'lucide-react';

export function sourceKindMeta(kind: string): { label: string; icon: LucideIcon } {
  switch (kind) {
    case 'resume':
      return { label: 'Resume', icon: FileText };
    case 'cover_letter':
      return { label: 'Cover letter', icon: FileText };
    case 'document':
      return { label: 'Document', icon: File };
    case 'dataset':
      return { label: 'Dataset', icon: FileSpreadsheet };
    case 'note':
      return { label: 'Note', icon: FileText };
    default:
      return {
        label: kind ? `${kind[0].toUpperCase()}${kind.slice(1)}` : 'File',
        icon: File,
      };
  }
}

export type ActivityTone = 'default' | 'accent' | 'success' | 'warning';

export function activityMeta(eventType: string): { icon: LucideIcon; tone: ActivityTone } {
  if (eventType.startsWith('source.uploaded')) {
    return { icon: Upload, tone: 'accent' };
  }
  if (eventType.startsWith('source.deleted')) {
    return { icon: Trash2, tone: 'warning' };
  }
  if (eventType.startsWith('category.')) {
    return { icon: FolderKanban, tone: eventType.endsWith('.deleted') ? 'warning' : 'accent' };
  }
  if (eventType.startsWith('profile.')) {
    return { icon: UserRound, tone: 'default' };
  }
  if (eventType.startsWith('fill.')) {
    return { icon: ClipboardCheck, tone: 'success' };
  }
  return { icon: Activity, tone: 'default' };
}

export const activityToneClasses: Record<ActivityTone, string> = {
  default: 'bg-secondary text-muted-foreground',
  accent: 'bg-accent/10 text-accent',
  success: 'bg-success/10 text-success',
  warning: 'bg-warning/10 text-warning',
};

export type ActivityCategory = 'sources' | 'profile' | 'categories' | 'fills' | 'system';

export function activityCategory(eventType: string): ActivityCategory {
  if (eventType.startsWith('source.')) {
    return 'sources';
  }
  if (eventType.startsWith('category.')) {
    return 'categories';
  }
  if (eventType.startsWith('profile.')) {
    return 'profile';
  }
  if (eventType.startsWith('fill.')) {
    return 'fills';
  }
  return 'system';
}
