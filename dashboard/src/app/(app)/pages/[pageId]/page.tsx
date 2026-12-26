import { PageEditorView } from "@/features/pages/views/page-editor-view";

export default async function EditPagePage({ params }: { params: Promise<{ pageId: string }> }) {
  const { pageId } = await params;
  return <PageEditorView pageId={pageId} />;
}
