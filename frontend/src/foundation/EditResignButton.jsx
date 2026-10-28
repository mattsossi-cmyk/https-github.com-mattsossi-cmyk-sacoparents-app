// Unlocks a signed Foundation Statement for changes. The signature is removed right away; the parent signs again after.
import React from 'react';
import { PencilLine } from 'lucide-react';

import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter,
  AlertDialogHeader, AlertDialogTitle, AlertDialogTrigger,
} from '../components/ui/alert-dialog';

export function EditResignButton({ onConfirm, className }) {
  return (
    <AlertDialog>
      <AlertDialogTrigger asChild>
        <button type="button" data-testid="statement-edit-resign-btn" className={className}>
          <PencilLine size={18} aria-hidden="true" /> Edit and re-sign
        </button>
      </AlertDialogTrigger>
      <AlertDialogContent data-testid="statement-edit-resign-dialog">
        <AlertDialogHeader>
          <AlertDialogTitle>Edit your signed statement?</AlertDialogTitle>
          <AlertDialogDescription>
            Your signature will be removed now. Your answers stay as they are. When you&rsquo;ve made your changes, sign again in the last
            section.
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel data-testid="statement-edit-resign-cancel">Keep it signed</AlertDialogCancel>
          <AlertDialogAction data-testid="statement-edit-resign-confirm" onClick={onConfirm}>
            Remove signature and edit
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}
