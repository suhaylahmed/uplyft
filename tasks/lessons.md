# Lessons Learned

## 2024-04-22: FastAPI Streaming + File Uploads

### Problem
SSE streaming endpoint with file uploads was failing silently - the loading screen showed forever.

### Root Causes

1. **FastAPI UploadFile lifecycle issue**: When using `StreamingResponse`, the `UploadFile` object is closed/released BEFORE the async generator runs. Reading `await resume.read()` inside the generator fails silently.

   **Rule**: Always read file content BEFORE creating the generator:
   ```python
   # BAD - file may be closed when generator runs
   async def event_generator():
       content = await resume.read()  # May fail!

   # GOOD - read before generator
   file_content = await resume.read()
   async def event_generator():
       # Use file_content (captured from outer scope)
   ```

2. **Premature state updates**: Setting `isStreaming=true` and `isLoading=false` before actually receiving streaming data means if the fetch fails immediately, UI is in a bad state.

   **Rule**: Only update loading states AFTER receiving first successful event:
   ```javascript
   onProfile: (data) => {
       if (!streamingStarted) {
           streamingStarted = true;
           setIsStreaming(true);
           setIsLoading(false); // Now safe to hide loader
       }
   }
   ```

3. **Double error handling**: If `onError` callback triggers fallback AND the function throws (caught by outer try/catch), fallback runs twice.

   **Rule**: Use a flag to prevent duplicate fallback calls:
   ```javascript
   let fallbackTriggered = false;
   const triggerFallback = async () => {
       if (fallbackTriggered) return;
       fallbackTriggered = true;
       // ... fallback logic
   };
   ```

4. **Error callback + throw**: Calling `onError` callback AND throwing the error causes both callback handler and catch block to run.

   **Rule**: Either call the error callback OR throw, not both:
   ```javascript
   catch (error) {
       onError?.(error);
       // Don't re-throw if using callback pattern
   }
   ```

### Testing Checklist for Streaming Features
- [ ] Test with network disconnected mid-stream
- [ ] Test with server returning 500 error
- [ ] Test with slow network (throttled)
- [ ] Test with empty response (no jobs found)
- [ ] Verify fallback to batch API works
- [ ] Verify loading states update correctly at each phase

## A feature the user says exists on another page
- **Mistake**: Asked to reuse the template picker "used in Tailor", I added it to Enhance, found Tailor no longer had one, and only mentioned it. The user then had to ask for Tailor too.
- **Rule**: If the user describes a feature as already on a page and it is missing there, treat that as a bug: fix it in the same change, or ask right away.
