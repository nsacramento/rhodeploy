-- ============================================================
-- Rho — Migration 003: safer instructor links + private My Files
-- Run once in Supabase > SQL Editor, BEFORE deploying the new code.
-- Safe to run twice. Deletes no data.
-- ============================================================

BEGIN;

-- ── 1. Invites: nobody but the student who made one can read it ──────────────
DROP POLICY IF EXISTS "invites_token_read" ON instructor_invites;

-- ── 2. Links: can be seen and removed by both people, but not created by hand ─
DROP POLICY IF EXISTS "instructor_students_access" ON instructor_students;
DROP POLICY IF EXISTS "instructor_students_read"   ON instructor_students;
DROP POLICY IF EXISTS "instructor_students_remove" ON instructor_students;

CREATE POLICY "instructor_students_read" ON instructor_students FOR SELECT
    USING (instructor_id = auth.uid() OR student_id = auth.uid());
CREATE POLICY "instructor_students_remove" ON instructor_students FOR DELETE
    USING (instructor_id = auth.uid() OR student_id = auth.uid());

-- ── 3. The only way to create a link: a valid, unexpired, unused invite ──────
CREATE OR REPLACE FUNCTION public.accept_instructor_invite(p_token TEXT)
RETURNS JSONB
LANGUAGE plpgsql SECURITY DEFINER SET search_path = ''
AS $$
DECLARE
    v_uid     UUID := auth.uid();
    v_student UUID;
BEGIN
    IF v_uid IS NULL THEN
        RETURN jsonb_build_object('ok', false, 'error', 'You must be signed in to accept an invite.');
    END IF;

    -- Lock the row so one invite can't be used twice at the same moment
    SELECT i.student_id INTO v_student
      FROM public.instructor_invites i
     WHERE i.token::text = p_token AND i.status = 'pending' AND i.expires_at > now()
       FOR UPDATE;

    IF v_student IS NULL THEN
        RETURN jsonb_build_object('ok', false, 'error', 'Invite not found, already used, or expired.');
    END IF;
    IF v_student = v_uid THEN
        RETURN jsonb_build_object('ok', false, 'error', 'You cannot be your own instructor.');
    END IF;
    IF NOT EXISTS (SELECT 1 FROM public.profiles p WHERE p.id = v_uid) THEN
        RETURN jsonb_build_object('ok', false, 'error', 'Save your profile first, then open the invite link again.');
    END IF;

    INSERT INTO public.instructor_students (instructor_id, student_id, status)
    VALUES (v_uid, v_student, 'accepted')
    ON CONFLICT (instructor_id, student_id) DO UPDATE SET status = 'accepted';

    UPDATE public.instructor_invites SET status = 'accepted' WHERE token::text = p_token;
    RETURN jsonb_build_object('ok', true, 'student_id', v_student);
END $$;

REVOKE ALL ON FUNCTION public.accept_instructor_invite(TEXT) FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION public.accept_instructor_invite(TEXT) TO authenticated;

-- ── 4. Ratings: only a linked instructor, only on that student's own flight ──
DROP POLICY IF EXISTS "inst_ratings_instructor" ON instructor_skill_ratings;
CREATE POLICY "inst_ratings_instructor" ON instructor_skill_ratings FOR ALL
    USING (instructor_id = auth.uid())
    WITH CHECK (
        instructor_id = auth.uid()
        AND EXISTS (SELECT 1 FROM instructor_students s
                     WHERE s.instructor_id = auth.uid()
                       AND s.student_id = instructor_skill_ratings.student_id
                       AND s.status = 'accepted')
        AND EXISTS (SELECT 1 FROM flights f
                     WHERE f.id = instructor_skill_ratings.flight_id
                       AND f.user_id = instructor_skill_ratings.student_id)
    );

-- ── 5. My Files: notes, checklists and uploads only their owner can open ─────
CREATE TABLE IF NOT EXISTS user_documents (
    id         UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    user_id    UUID NOT NULL DEFAULT auth.uid() REFERENCES auth.users(id) ON DELETE CASCADE,
    kind       TEXT NOT NULL CHECK (kind IN ('note', 'checklist', 'file')),
    title      TEXT NOT NULL,
    body       TEXT,
    path       TEXT,
    mime       TEXT,
    size_bytes BIGINT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
ALTER TABLE user_documents ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "user_documents_own" ON user_documents;
CREATE POLICY "user_documents_own" ON user_documents FOR ALL
    USING (user_id = auth.uid()) WITH CHECK (user_id = auth.uid());
CREATE INDEX IF NOT EXISTS user_documents_user_idx ON user_documents (user_id, kind, title);

-- Private storage. Each person's uploads go in a folder named with their user id.
INSERT INTO storage.buckets (id, name, public, file_size_limit)
VALUES ('user-files', 'user-files', false, 20971520)
ON CONFLICT (id) DO UPDATE SET public = false, file_size_limit = 20971520;

DROP POLICY IF EXISTS "user_files_own" ON storage.objects;
CREATE POLICY "user_files_own" ON storage.objects FOR ALL TO authenticated
    USING      (bucket_id = 'user-files' AND (storage.foldername(name))[1] = auth.uid()::text)
    WITH CHECK (bucket_id = 'user-files' AND (storage.foldername(name))[1] = auth.uid()::text);

-- ── 6. Favorites: each person's short list of procedures and techniques ───────
-- NULL means "not chosen yet", and Rho shows its starter list.
ALTER TABLE profiles ADD COLUMN IF NOT EXISTS favorites JSONB;

COMMIT;

-- ── 7. Review: every instructor link that exists today ───────────────────────
-- If you see a pair you don't recognize, someone may have used the old gap.
SELECT s.id, i.email AS instructor, st.email AS student, s.status
  FROM instructor_students s
  JOIN auth.users i  ON i.id  = s.instructor_id
  JOIN auth.users st ON st.id = s.student_id;
