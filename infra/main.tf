terraform {
  required_version = ">= 1.6.0"
  required_providers {
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 2.30"
    }
  }
}

provider "kubernetes" {
  config_path = "~/.kube/config"
}

resource "kubernetes_namespace" "cosmic" {
  metadata {
    name = "cosmic-second-brain"
  }
}

resource "kubernetes_deployment" "cosmic_api" {
  metadata {
    name      = "cosmic-second-brain"
    namespace = kubernetes_namespace.cosmic.metadata[0].name
  }
  spec {
    replicas = 2
    selector {
      match_labels = {
        app = "cosmic-second-brain"
      }
    }
    template {
      metadata {
        labels = {
          app = "cosmic-second-brain"
        }
      }
      spec {
        container {
          image = "ghcr.io/pathak195195/cosmic-second-brain:latest"
          name  = "cosmic-api"
          port {
            container_port = 8000
          }
        }
      }
    }
  }
}