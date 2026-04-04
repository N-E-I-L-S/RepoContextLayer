@echo off
set BASE=search\
echo "Resolving Intent..."
@REM call python "%BASE%intent_strategy_resolver.py" || goto :error
call python "%BASE%retrieval_engine.py" || goto :error
@REM call python "%BASE%cross_encoder.py" || goto :error
exit /b 0

:error
echo Error occurred. Stopping pipeline.
pause
exit /b 1