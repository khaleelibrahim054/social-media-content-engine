import { Button } from "@/components/ui/button";
import { Icon } from "@/components/ui/icon";
import { t } from "@/lib/i18n";
import { LIMITS } from "@/constants/limits";
import { pageCount } from "@/lib/format";

interface PaginationProps {
  page: number; // 1-based
  total: number;
  onChange: (page: number) => void;
  size?: number;
}

export function Pagination({ page, total, onChange, size = LIMITS.pageSize }: PaginationProps) {
  const last = pageCount(total, size);
  return (
    <nav aria-label={t("common.pagination")} className="mt-3 flex items-center justify-between gap-2 text-sm">
      <span>{t("common.page_of", { page, last, total })}</span>
      <div className="flex gap-2">
        <Button variant="outline" size="sm" disabled={page <= 1} onClick={() => onChange(page - 1)}>
          <Icon name="previous" />
          {t("common.previous")}
        </Button>
        <Button variant="outline" size="sm" disabled={page >= last} onClick={() => onChange(page + 1)}>
          {t("common.next")}
          <Icon name="next" />
        </Button>
      </div>
    </nav>
  );
}
