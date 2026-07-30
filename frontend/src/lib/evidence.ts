export const MAX_EVIDENCE_FILE_SIZE_MB = 25;
export const MAX_EVIDENCE_FILE_SIZE_BYTES = MAX_EVIDENCE_FILE_SIZE_MB * 1024 * 1024;
export const EVIDENCE_FILE_SIZE_HELP_TEXT = `Tamaño máximo: ${MAX_EVIDENCE_FILE_SIZE_MB} MB por archivo.`;

export function assertEvidenceFileSize(file: File | null): void {
  if (file && file.size > MAX_EVIDENCE_FILE_SIZE_BYTES) {
    throw new Error(`El archivo supera el tamaño máximo permitido de ${MAX_EVIDENCE_FILE_SIZE_MB} MB.`);
  }
}
