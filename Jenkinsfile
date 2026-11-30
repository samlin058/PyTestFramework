pipeline {
  agent any

  parameters {
    string(
      name: 'API_BASE_URL',
      // Jenkins 在容器内时，127.0.0.1 指向容器自己；Docker Desktop 用 host.docker.internal 访问宿主机
      defaultValue: 'http://host.docker.internal:8000/',
      description: '被测 API 地址（容器内勿用 127.0.0.1）'
    )
  }

  environment {
    ENV = 'test'
    PYTHONUNBUFFERED = '1'
    API_BASE_URL = "${params.API_BASE_URL}"
  }

  stages {
    stage('Setup') {
      steps {
        sh '''
          python -m venv .venv || true
          . .venv/bin/activate
          pip install -U pip
          pip install -r requirements.txt
        '''
      }
    }

    stage('Test') {
      steps {
        sh '''
          . .venv/bin/activate
          echo "API_BASE_URL=${API_BASE_URL}"
          mkdir -p reports/allure-results
          pytest -m api --alluredir=reports/allure-results --clean-alluredir
        '''
      }
    }

    stage('Allure Report') {
      steps {
        sh '''
          if command -v allure >/dev/null 2>&1; then
            allure generate reports/allure-results -o reports/allure-report --clean
          else
            echo "allure CLI not found; raw results kept in reports/allure-results"
          fi
        '''
        allure includeProperties: false, jdk: '', results: [[path: 'reports/allure-results']]
      }
    }

    stage('Notify') {
      steps {
        echo 'Detailed results are sent by pytest_terminal_summary when NOTIFY_WEBHOOK is set.'
        sh '''
          . .venv/bin/activate
          # Pipeline-level fallback (useful if Test stage aborted before pytest summary).
          if [ -n "${NOTIFY_WEBHOOK:-}" ] && [ "${NOTIFY_PIPELINE:-0}" = "1" ]; then
            python -c "from service.report_ci.notify import notify_from_env; notify_from_env('PyTestFramework', 'Jenkins pipeline finished: ${BUILD_URL:-}')"
          fi
        '''
      }
    }
  }

  post {
    always {
      archiveArtifacts artifacts: 'reports/**/*', allowEmptyArchive: true
    }
  }
}

