@echo off
rem Build an iSAQB curriculum via the prebuilt builder image. Renders into .\build.
rem   curriculum-build.bat              all languages x formats
rem   curriculum-build.bat pdf DE       single format + language
rem   curriculum-build.bat pdf DE REMARKS
setlocal

set "IMAGE=ghcr.io/isaqb-org/curriculum-builder:2026.4-rev0"
set "DIGEST=sha256:4099b841abbda739a5abac51f80ee77732c7ac269e6d3d85619e250487588886"

set "REF=%IMAGE%"
if defined DIGEST set "REF=%IMAGE%@%DIGEST%"

set "REPO_ROOT=%~dp0"
if "%REPO_ROOT:~-1%"=="\" set "REPO_ROOT=%REPO_ROOT:~0,-1%"

rem build.config is read inside the container from /project; only forward host overrides.
set "ENVOPTS="
if defined CURRICULUM_FILE set "ENVOPTS=%ENVOPTS% -e CURRICULUM_FILE=%CURRICULUM_FILE%"
if defined LANGUAGES       set "ENVOPTS=%ENVOPTS% -e LANGUAGES=%LANGUAGES%"
if defined SUFFIX_TAGS      set "ENVOPTS=%ENVOPTS% -e SUFFIX_TAGS=%SUFFIX_TAGS%"
if defined PREPRESS         set "ENVOPTS=%ENVOPTS% -e PREPRESS=%PREPRESS%"
if not defined RELEASE_VERSION set "RELEASE_VERSION=LocalBuild"

rem Only in this repository: interactive comparison 2025.1 to 2027.1 (full and HTML builds).
rem Needs Python 3. Without it, the page is skipped.
set "PAGE="
if "%~1"=="" set "PAGE=1"
if /i "%~1"=="html" set "PAGE=1"
if defined PAGE python --version >nul 2>&1 || set "PAGE="
if defined PAGE (
  pushd "%REPO_ROOT%"
  python documentation\tools\changes-page\build.py || (popd & exit /b 1)
  popd
)

docker pull "%REF%" >nul || exit /b 1

docker run --rm ^
  -v "%REPO_ROOT%:/project" ^
  -w /project ^
  %ENVOPTS% ^
  -e "RELEASE_VERSION=%RELEASE_VERSION%" ^
  "%REF%" %*
if errorlevel 1 exit /b 1

echo Done. Output in %REPO_ROOT%\build\
endlocal
