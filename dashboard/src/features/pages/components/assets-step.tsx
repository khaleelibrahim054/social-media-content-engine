"use client";

import { Button } from "@/components/ui/button";
import { Icon } from "@/components/ui/icon";
import { EmptyState, ErrorNote } from "@/components/shared/state-notes";
import { useAction } from "@/components/shared/use-action";
import { t } from "@/lib/i18n";
import { deleteAsset, uploadAsset } from "@/services/pages-service";
import { useAssets, usePage } from "../hooks/use-pages";

export function AssetsStep({ pageId, canManage }: { pageId: string; canManage: boolean }) {
  const { assets, refresh } = useAssets(pageId);
  const { refresh: refreshPage } = usePage(pageId);
  const action = useAction();

  const reload = async () => {
    await refresh();
    await refreshPage();
  };
  const upload = async (file: File | undefined) => {
    if (!file) return;
    const result = await action.run(() => uploadAsset(pageId, file));
    if (result.ok) await reload();
  };
  const remove = async (name: string) => {
    const result = await action.run(() => deleteAsset(pageId, name));
    if (result.ok) await reload();
  };

  return (
    <>
      {assets.length === 0 ? <EmptyState message={t("pages.assets.empty")} /> : (
        <ul className="flex flex-col gap-2">
          {assets.map((asset) => (
            <li key={asset.name} className="flex items-center justify-between gap-2 rounded-md border border-border p-2 text-sm">
              <a className="min-w-0 truncate underline" href={asset.url} target="_blank" rel="noreferrer">{asset.name}</a>
              {canManage ? (
                <Button type="button" variant="ghost" size="sm" aria-label={t("pages.assets.delete", { name: asset.name })} onClick={() => remove(asset.name)}>
                  <Icon name="delete" />
                </Button>
              ) : null}
            </li>
          ))}
        </ul>
      )}
      {canManage ? (
        <div className="flex flex-col gap-1">
          <label htmlFor="asset-file" className="text-sm font-medium">{t("pages.assets.upload")}</label>
          <input id="asset-file" type="file" disabled={action.pending} onChange={(event) => upload(event.target.files?.[0])} />
        </div>
      ) : null}
      <ErrorNote message={action.error} />
    </>
  );
}
