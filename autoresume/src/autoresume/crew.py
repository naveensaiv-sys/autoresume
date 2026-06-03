from crewai import Agent, Crew, Process, Task
from crewai.project import CrewBase, agent, crew, task
from crewai.agents.agent_builder.base_agent import BaseAgent
from crewai_tools import FileReadTool, ScrapeWebsiteTool

from autoresume.tools.application_tools import (
    ListPendingJobsTool,
    MarkJobProcessedTool,
    SaveApplicationPackTool,
)
from autoresume.tools.auto_apply_tool import AutoApplyTool


@CrewBase
class Autoresume:
    """AutoResume — AI job application crew with one-click auto-submit."""

    agents: list[BaseAgent]
    tasks: list[Task]

    @agent
    def job_analyst(self) -> Agent:
        return Agent(
            config=self.agents_config["job_analyst"],  # type: ignore[index]
            tools=[
                ScrapeWebsiteTool(),
                FileReadTool(),
                ListPendingJobsTool(),
            ],
            verbose=True,
        )

    @agent
    def application_strategist(self) -> Agent:
        return Agent(
            config=self.agents_config["application_strategist"],  # type: ignore[index]
            tools=[FileReadTool()],
            verbose=True,
        )

    @agent
    def cover_letter_writer(self) -> Agent:
        return Agent(
            config=self.agents_config["cover_letter_writer"],  # type: ignore[index]
            verbose=True,
        )

    @agent
    def application_coordinator(self) -> Agent:
        return Agent(
            config=self.agents_config["application_coordinator"],  # type: ignore[index]
            tools=[
                SaveApplicationPackTool(),
                MarkJobProcessedTool(),
                FileReadTool(),
            ],
            verbose=True,
        )

    @agent
    def auto_submitter(self) -> Agent:
        return Agent(
            config=self.agents_config["auto_submitter"],  # type: ignore[index]
            tools=[AutoApplyTool()],
            verbose=True,
        )

    @task
    def analyze_job_task(self) -> Task:
        return Task(
            config=self.tasks_config["analyze_job_task"],  # type: ignore[index]
        )

    @task
    def tailor_resume_task(self) -> Task:
        return Task(
            config=self.tasks_config["tailor_resume_task"],  # type: ignore[index]
            context=[self.analyze_job_task()],
        )

    @task
    def write_cover_letter_task(self) -> Task:
        return Task(
            config=self.tasks_config["write_cover_letter_task"],  # type: ignore[index]
            context=[self.analyze_job_task(), self.tailor_resume_task()],
        )

    @task
    def package_application_task(self) -> Task:
        return Task(
            config=self.tasks_config["package_application_task"],  # type: ignore[index]
            context=[
                self.analyze_job_task(),
                self.tailor_resume_task(),
                self.write_cover_letter_task(),
            ],
        )

    @task
    def auto_apply_task(self) -> Task:
        return Task(
            config=self.tasks_config["auto_apply_task"],  # type: ignore[index]
            context=[self.package_application_task()],
            output_file="output/latest_auto_apply_result.md",
        )

    @crew
    def crew(self) -> Crew:
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            process=Process.sequential,
            verbose=True,
        )
