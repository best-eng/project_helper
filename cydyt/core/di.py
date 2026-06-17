"""Composition root.

The single place where concrete implementations are constructed and wired into
use cases — the Python equivalent of the brief's `get_it`/`injectable` graph.
Everything outside this module depends on interfaces, not implementations.

Tests build their own Container (often with a FixedClock and/or a custom
AIProvider) to exercise the exact same graph the app uses.
"""

from __future__ import annotations

from .clock import Clock, SystemClock
from .config import Settings, get_settings
from .security import Security


class Container:
    def __init__(
        self,
        settings: Settings | None = None,
        clock: Clock | None = None,
        *,
        ai_provider=None,
        transcription_provider=None,
    ) -> None:
        # Imports are local to keep this module import-light and avoid cycles.
        from cydyt.features.auth.data.memory_repository import InMemoryAuthRepository
        from cydyt.features.auth.domain.usecases import (
            GetCurrentUserUseCase,
            RequestPasswordResetUseCase,
            ResetPasswordUseCase,
            SignInUseCase,
            SignUpUseCase,
        )
        from cydyt.features.capture.data.memory_storage import InMemoryStorageRepository
        from cydyt.features.capture.domain.usecases import TranscribeAudioUseCase
        from cydyt.features.profile.domain.usecases import (
            DeleteAccountUseCase,
            ExportUserDataUseCase,
            UpdateProfileUseCase,
        )
        from cydyt.features.thoughts.data.memory_quota import InMemoryQuotaService
        from cydyt.features.thoughts.data.memory_repositories import (
            InMemoryGoalsRepository,
            InMemoryIdeasRepository,
            InMemoryTasksRepository,
            InMemoryThoughtsRepository,
        )
        from cydyt.features.thoughts.domain.usecases import (
            DeleteGoalUseCase,
            DeleteIdeaUseCase,
            DeleteTaskUseCase,
            DeleteThoughtUseCase,
            GetAnalyticsUseCase,
            GetThoughtUseCase,
            ListGoalsUseCase,
            ListIdeasUseCase,
            ListTasksUseCase,
            ListThoughtsUseCase,
            ProcessThoughtUseCase,
            ReprocessThoughtUseCase,
            UpdateGoalUseCase,
            UpdateIdeaUseCase,
            UpdateTaskUseCase,
            UpdateThoughtUseCase,
        )

        self.settings = settings or get_settings()
        self.clock: Clock = clock or SystemClock()
        self.debug_reset_tokens = not self.settings.is_production

        # --- infrastructure / services ---
        self.security = Security(
            self.settings.jwt_secret,
            self.clock,
            expires_minutes=self.settings.jwt_expires_minutes,
            pbkdf2_iterations=self.settings.pbkdf2_iterations,
        )
        self.auth_repository = InMemoryAuthRepository(self.clock)
        self.thoughts_repository = InMemoryThoughtsRepository()
        self.tasks_repository = InMemoryTasksRepository()
        self.goals_repository = InMemoryGoalsRepository()
        self.ideas_repository = InMemoryIdeasRepository()
        self.storage_repository = InMemoryStorageRepository()
        self.quota_service = InMemoryQuotaService(self.clock)

        self.ai_provider = ai_provider or self._build_ai_provider(self.settings)
        self.transcription_provider = transcription_provider or self._build_transcription_provider(
            self.settings
        )

        # --- auth use cases ---
        self.sign_up = SignUpUseCase(
            self.auth_repository,
            self.security,
            self.clock,
            min_password_length=self.settings.min_password_length,
        )
        self.sign_in = SignInUseCase(self.auth_repository, self.security)
        self.get_current_user = GetCurrentUserUseCase(self.auth_repository)
        self.request_password_reset = RequestPasswordResetUseCase(
            self.auth_repository, self.security
        )
        self.reset_password = ResetPasswordUseCase(
            self.auth_repository,
            self.security,
            min_password_length=self.settings.min_password_length,
        )

        # --- thoughts use cases ---
        pipeline_deps = dict(
            thoughts=self.thoughts_repository,
            tasks=self.tasks_repository,
            goals=self.goals_repository,
            ideas=self.ideas_repository,
            ai=self.ai_provider,
            quota=self.quota_service,
            clock=self.clock,
            daily_quota=self.settings.daily_quota,
        )
        self.process_thought = ProcessThoughtUseCase(**pipeline_deps)
        self.reprocess_thought = ReprocessThoughtUseCase(**pipeline_deps)
        self.list_thoughts = ListThoughtsUseCase(self.thoughts_repository)
        self.get_thought = GetThoughtUseCase(
            self.thoughts_repository,
            self.tasks_repository,
            self.goals_repository,
            self.ideas_repository,
        )
        self.update_thought = UpdateThoughtUseCase(self.thoughts_repository, self.clock)
        self.delete_thought = DeleteThoughtUseCase(
            self.thoughts_repository,
            self.tasks_repository,
            self.goals_repository,
            self.ideas_repository,
        )

        # --- derived collection use cases ---
        self.list_tasks = ListTasksUseCase(self.tasks_repository)
        self.update_task = UpdateTaskUseCase(self.tasks_repository)
        self.delete_task = DeleteTaskUseCase(self.tasks_repository)
        self.list_goals = ListGoalsUseCase(self.goals_repository)
        self.update_goal = UpdateGoalUseCase(self.goals_repository)
        self.delete_goal = DeleteGoalUseCase(self.goals_repository)
        self.list_ideas = ListIdeasUseCase(self.ideas_repository)
        self.update_idea = UpdateIdeaUseCase(self.ideas_repository)
        self.delete_idea = DeleteIdeaUseCase(self.ideas_repository)
        self.get_analytics = GetAnalyticsUseCase(
            self.thoughts_repository,
            self.tasks_repository,
            self.goals_repository,
            self.ideas_repository,
            self.clock,
        )

        # --- capture ---
        self.transcribe_audio = TranscribeAudioUseCase(
            self.storage_repository, self.transcription_provider
        )

        # --- profile ---
        self.update_profile = UpdateProfileUseCase(self.auth_repository)
        self.export_user_data = ExportUserDataUseCase(
            self.auth_repository,
            self.thoughts_repository,
            self.tasks_repository,
            self.goals_repository,
            self.ideas_repository,
            self.clock,
        )
        self.delete_account = DeleteAccountUseCase(
            self.auth_repository,
            self.thoughts_repository,
            self.tasks_repository,
            self.goals_repository,
            self.ideas_repository,
            self.storage_repository,
        )

    @staticmethod
    def _build_ai_provider(settings: Settings):
        from cydyt.features.thoughts.data.ai_rule_based import RuleBasedAIProvider

        choice = settings.ai_provider.lower()
        if choice == "rule_based":
            return RuleBasedAIProvider()
        if choice == "openai" or (choice == "auto" and settings.openai_api_key):
            from cydyt.features.thoughts.data.ai_openai import OpenAIProvider

            return OpenAIProvider(settings)
        return RuleBasedAIProvider()

    @staticmethod
    def _build_transcription_provider(settings: Settings):
        from cydyt.features.capture.data.whisper_stub import (
            NotConfiguredTranscriptionProvider,
        )

        choice = settings.transcription_provider.lower()
        if choice == "stub":
            return NotConfiguredTranscriptionProvider()
        if choice == "openai" or (choice == "auto" and settings.openai_api_key):
            from cydyt.features.capture.data.whisper_openai import OpenAIWhisperProvider

            return OpenAIWhisperProvider(settings)
        return NotConfiguredTranscriptionProvider()
