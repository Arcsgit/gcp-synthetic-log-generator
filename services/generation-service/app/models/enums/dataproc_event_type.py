from enum import Enum


class DataprocEventType(str, Enum):
    """
    Dataproc event types covering all major operations.
    Reference: https://cloud.google.com/dataproc/docs/guides/audit-logging
    """

    # Job Events - Lifecycle
    JOB_SUBMIT = "JOB_SUBMIT"
    JOB_SETUP = "JOB_SETUP"
    JOB_START = "JOB_START"
    JOB_RUNNING = "JOB_RUNNING"
    JOB_COMPLETE = "JOB_COMPLETE"
    JOB_CANCEL = "JOB_CANCEL"
    JOB_ERROR = "JOB_ERROR"
    JOB_DELETE = "JOB_DELETE"

    # Cluster Events - Full Lifecycle
    CLUSTER_CREATE = "CLUSTER_CREATE"
    CLUSTER_UPDATE = "CLUSTER_UPDATE"
    CLUSTER_DELETE = "CLUSTER_DELETE"
    CLUSTER_START = "CLUSTER_START"
    CLUSTER_STOP = "CLUSTER_STOP"
    CLUSTER_DIAGNOSE = "CLUSTER_DIAGNOSE"
    CLUSTER_REPAIR = "CLUSTER_REPAIR"

    # Spark Application Events
    SPARK_APPLICATION_START = "SPARK_APPLICATION_START"
    SPARK_STAGE_START = "SPARK_STAGE_START"
    SPARK_STAGE_COMPLETE = "SPARK_STAGE_COMPLETE"
    SPARK_TASK_START = "SPARK_TASK_START"
    SPARK_TASK_COMPLETE = "SPARK_TASK_COMPLETE"
    SPARK_EXECUTOR_ADDED = "SPARK_EXECUTOR_ADDED"
    SPARK_EXECUTOR_REMOVED = "SPARK_EXECUTOR_REMOVED"
    SPARK_SQL_QUERY = "SPARK_SQL_QUERY"

    # YARN Events
    YARN_RESOURCE_MANAGER = "YARN_RESOURCE_MANAGER"
    YARN_NODE_MANAGER = "YARN_NODE_MANAGER"
    YARN_CONTAINER_ALLOCATED = "YARN_CONTAINER_ALLOCATED"
    YARN_CONTAINER_RELEASED = "YARN_CONTAINER_RELEASED"
    YARN_APPLICATION_SUBMIT = "YARN_APPLICATION_SUBMIT"

    # HDFS Events
    HDFS_NAMENODE = "HDFS_NAMENODE"
    HDFS_DATANODE = "HDFS_DATANODE"
    HDFS_BLOCK_REPORT = "HDFS_BLOCK_REPORT"
    HDFS_FILE_CREATE = "HDFS_FILE_CREATE"
    HDFS_FILE_DELETE = "HDFS_FILE_DELETE"

    # Autoscaler Events
    AUTOSCALER_SCALE_UP = "AUTOSCALER_SCALE_UP"
    AUTOSCALER_SCALE_DOWN = "AUTOSCALER_SCALE_DOWN"
    AUTOSCALER_POLICY_UPDATE = "AUTOSCALER_POLICY_UPDATE"

    # Batch & Workflow Events
    BATCH_CREATE = "BATCH_CREATE"
    BATCH_DELETE = "BATCH_DELETE"
    WORKFLOW_INSTANTIATE = "WORKFLOW_INSTANTIATE"
    WORKFLOW_COMPLETE = "WORKFLOW_COMPLETE"

    # Session Events (Interactive)
    SESSION_CREATE = "SESSION_CREATE"
    SESSION_DELETE = "SESSION_DELETE"
    SESSION_TERMINATE = "SESSION_TERMINATE"

    # Node Group Events
    NODE_GROUP_CREATE = "NODE_GROUP_CREATE"
    NODE_GROUP_RESIZE = "NODE_GROUP_RESIZE"
    NODE_GROUP_REPAIR = "NODE_GROUP_REPAIR"

    def get_method_name(self) -> str:
        """Get corresponding GCP API method name"""
        method_map = {
            "JOB_SUBMIT": "google.cloud.dataproc.v1.JobController.SubmitJob",
            "JOB_SETUP": "google.cloud.dataproc.v1.JobController.SubmitJobAsOperation",
            "JOB_START": "google.cloud.dataproc.v1.JobController.SubmitJobAsOperation",
            "JOB_RUNNING": "google.cloud.dataproc.v1.JobController.GetJob",
            "JOB_COMPLETE": "google.cloud.dataproc.v1.JobController.GetJob",
            "JOB_CANCEL": "google.cloud.dataproc.v1.JobController.CancelJob",
            "JOB_ERROR": "google.cloud.dataproc.v1.JobController.GetJob",
            "JOB_DELETE": "google.cloud.dataproc.v1.JobController.DeleteJob",
            "CLUSTER_CREATE": "google.cloud.dataproc.v1.ClusterController.CreateCluster",
            "CLUSTER_UPDATE": "google.cloud.dataproc.v1.ClusterController.UpdateCluster",
            "CLUSTER_DELETE": "google.cloud.dataproc.v1.ClusterController.DeleteCluster",
            "CLUSTER_START": "google.cloud.dataproc.v1.ClusterController.StartCluster",
            "CLUSTER_STOP": "google.cloud.dataproc.v1.ClusterController.StopCluster",
            "CLUSTER_DIAGNOSE": "google.cloud.dataproc.v1.ClusterController.DiagnoseCluster",
            "CLUSTER_REPAIR": "google.cloud.dataproc.v1.ClusterController.RepairCluster",
            "SPARK_APPLICATION_START": "org.apache.spark.SparkContext.start",
            "SPARK_STAGE_START": "org.apache.spark.scheduler.DAGScheduler.submitStage",
            "SPARK_STAGE_COMPLETE": "org.apache.spark.scheduler.DAGScheduler.handleStageCompleted",
            "SPARK_TASK_START": "org.apache.spark.scheduler.TaskScheduler.submitTasks",
            "SPARK_TASK_COMPLETE": "org.apache.spark.scheduler.TaskScheduler.handleTaskCompletion",
            "SPARK_EXECUTOR_ADDED": "org.apache.spark.scheduler.cluster.CoarseGrainedSchedulerBackend.RegisterExecutor",
            "SPARK_EXECUTOR_REMOVED": "org.apache.spark.scheduler.cluster.CoarseGrainedSchedulerBackend.RemoveExecutor",
            "SPARK_SQL_QUERY": "org.apache.spark.sql.execution.SQLExecution.withNewExecutionId",
            "YARN_RESOURCE_MANAGER": "org.apache.hadoop.yarn.server.resourcemanager.ResourceTrackerService",
            "YARN_NODE_MANAGER": "org.apache.hadoop.yarn.server.nodemanager.NodeStatusUpdaterImpl",
            "YARN_CONTAINER_ALLOCATED": "org.apache.hadoop.yarn.server.resourcemanager.scheduler.AppSchedulingInfo.allocate",
            "YARN_CONTAINER_RELEASED": "org.apache.hadoop.yarn.server.resourcemanager.rmcontainer.RMContainerImpl.release",
            "YARN_APPLICATION_SUBMIT": "org.apache.hadoop.yarn.server.resourcemanager.ClientRMService.submitApplication",
            "HDFS_NAMENODE": "org.apache.hadoop.hdfs.StateChange",
            "HDFS_DATANODE": "org.apache.hadoop.hdfs.server.datanode.DataNode",
            "HDFS_BLOCK_REPORT": "org.apache.hadoop.hdfs.server.namenode.FSNamesystem.processReport",
            "HDFS_FILE_CREATE": "org.apache.hadoop.hdfs.StateChange.DIR",
            "HDFS_FILE_DELETE": "org.apache.hadoop.hdfs.StateChange.DIR",
            "AUTOSCALER_SCALE_UP": "google.cloud.dataproc.autoscaler.ScaleUp",
            "AUTOSCALER_SCALE_DOWN": "google.cloud.dataproc.autoscaler.ScaleDown",
            "AUTOSCALER_POLICY_UPDATE": "google.cloud.dataproc.v1.AutoscalingPolicyService.UpdateAutoscalingPolicy",
            "BATCH_CREATE": "google.cloud.dataproc.v1.BatchController.CreateBatch",
            "BATCH_DELETE": "google.cloud.dataproc.v1.BatchController.DeleteBatch",
            "WORKFLOW_INSTANTIATE": "google.cloud.dataproc.v1.WorkflowTemplateService.InstantiateWorkflowTemplate",
            "WORKFLOW_COMPLETE": "google.cloud.dataproc.v1.WorkflowTemplateService.GetWorkflowTemplate",
            "SESSION_CREATE": "google.cloud.dataproc.v1.SessionController.CreateSession",
            "SESSION_DELETE": "google.cloud.dataproc.v1.SessionController.DeleteSession",
            "SESSION_TERMINATE": "google.cloud.dataproc.v1.SessionController.TerminateSession",
            "NODE_GROUP_CREATE": "google.cloud.dataproc.v1.NodeGroupController.CreateNodeGroup",
            "NODE_GROUP_RESIZE": "google.cloud.dataproc.v1.NodeGroupController.ResizeNodeGroup",
            "NODE_GROUP_REPAIR": "google.cloud.dataproc.v1.NodeGroupController.RepairNodeGroup",
        }
        return method_map.get(self.value, "google.cloud.dataproc.v1.JobController.SubmitJob")

    def get_display_name(self) -> str:
        """Get human-readable display name"""
        return self.value.replace("_", " ").title()

    def get_component(self) -> str:
        """Get the component this event belongs to"""
        if self.value.startswith("JOB"):
            return "JOB"
        elif self.value.startswith("CLUSTER"):
            return "CLUSTER"
        elif self.value.startswith("SPARK"):
            return "SPARK"
        elif self.value.startswith("YARN"):
            return "YARN"
        elif self.value.startswith("HDFS"):
            return "HDFS"
        elif self.value.startswith("AUTOSCALER"):
            return "AUTOSCALER"
        elif self.value.startswith("BATCH"):
            return "BATCH"
        elif self.value.startswith("WORKFLOW"):
            return "WORKFLOW"
        elif self.value.startswith("SESSION"):
            return "SESSION"
        elif self.value.startswith("NODE_GROUP"):
            return "NODE_GROUP"
        return "UNKNOWN"

class DataprocJobType(str, Enum):
    """Dataproc job types"""
    SPARK = "SPARK"
    PYSPARK = "PYSPARK"
    SPARK_SQL = "SPARK_SQL"
    SPARK_R = "SPARK_R"
    HIVE = "HIVE"
    HADOOP = "HADOOP"
    PIG = "PIG"
    PRESTO = "PRESTO"

class DataprocJobState(str, Enum):
    """Dataproc job states"""
    PENDING = "PENDING"
    SETUP_DONE = "SETUP_DONE"
    RUNNING = "RUNNING"
    DONE = "DONE"
    ERROR = "ERROR"
    CANCELLED = "CANCELLED"
    ATTEMPT_FAILURE = "ATTEMPT_FAILURE"

class DataprocClusterState(str, Enum):
    """Dataproc cluster states"""
    CREATING = "CREATING"
    RUNNING = "RUNNING"
    UPDATING = "UPDATING"
    STOPPING = "STOPPING"
    STOPPED = "STOPPED"
    STARTING = "STARTING"
    DELETING = "DELETING"
    ERROR = "ERROR"

class DataprocErrorType(str, Enum):
    """Dataproc error types"""
    OUT_OF_MEMORY = "OUT_OF_MEMORY"
    CLUSTER_NOT_FOUND = "CLUSTER_NOT_FOUND"
    INSUFFICIENT_RESOURCES = "INSUFFICIENT_RESOURCES"
    DRIVER_ERROR = "DRIVER_ERROR"
    EXECUTOR_ERROR = "EXECUTOR_ERROR"
    PERMISSION_DENIED = "PERMISSION_DENIED"
    TIMEOUT = "TIMEOUT"
    INVALID_ARGUMENT = "INVALID_ARGUMENT"
    QUOTA_EXCEEDED = "QUOTA_EXCEEDED"
    NETWORK_ERROR = "NETWORK_ERROR"

    def get_code(self) -> int:
        """Get gRPC status code"""
        code_map = {
            "OUT_OF_MEMORY": 13,  # INTERNAL
            "CLUSTER_NOT_FOUND": 5,  # NOT_FOUND
            "INSUFFICIENT_RESOURCES": 8,  # RESOURCE_EXHAUSTED
            "DRIVER_ERROR": 13,  # INTERNAL
            "EXECUTOR_ERROR": 13,  # INTERNAL
            "PERMISSION_DENIED": 7,  # PERMISSION_DENIED
            "TIMEOUT": 4,  # DEADLINE_EXCEEDED
            "INVALID_ARGUMENT": 3,  # INVALID_ARGUMENT
            "QUOTA_EXCEEDED": 8,  # RESOURCE_EXHAUSTED
            "NETWORK_ERROR": 14,  # UNAVAILABLE
        }
        return code_map.get(self.value, 13)

    def get_message(self) -> str:
        """Get error message"""
        message_map = {
            "OUT_OF_MEMORY": "Job failed due to OutOfMemoryError in executor",
            "CLUSTER_NOT_FOUND": "Cluster not found or has been deleted",
            "INSUFFICIENT_RESOURCES": "Insufficient resources to fulfill the request",
            "DRIVER_ERROR": "Driver process exited with non-zero status",
            "EXECUTOR_ERROR": "Executor lost due to node failure",
            "PERMISSION_DENIED": "Permission denied to access resources",
            "TIMEOUT": "Operation timed out",
            "INVALID_ARGUMENT": "Invalid argument provided",
            "QUOTA_EXCEEDED": "Quota exceeded for resource usage",
            "NETWORK_ERROR": "Network connection error",
        }
        return message_map.get(self.value, "Unknown error occurred")
