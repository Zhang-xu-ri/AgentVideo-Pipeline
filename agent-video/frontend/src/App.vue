<script setup>
import { computed, onMounted, ref } from 'vue'

const apiBase = ref('http://127.0.0.1:8000')
const projectName = ref('demo-short')
const mediaFolder = ref('C:\\Users\\Lenovo\\Desktop\\exam')
const scriptText = ref('Opening: introduce the topic and hook.\nMiddle: show the strongest visual details.\nClosing: summarize the value and invite action.')
const currentProject = ref(null)
const assets = ref([])
const timeline = ref(null)
const transcript = ref(null)
const templates = ref([])
const systemStatus = ref(null)
const jobsList = ref([])
const selectedTemplate = ref('vertical_short')
const batchTemplateIds = ref(['vertical_short', 'horizontal_review'])
const removeWordsText = ref('um uh')
const asrModelSize = ref('small')
const asrLanguage = ref('')
const renderResult = ref(null)
const batchResult = ref(null)
const silenceResult = ref(null)
const silenceNoiseDb = ref(-35)
const silenceMinDuration = ref(0.4)
const renderLog = ref('')
const busy = ref(false)
const status = ref('Ready')
const error = ref('')
const language = ref(localStorage.getItem('agent-video-language') || 'zh')
const selectedFiles = ref([])
const dragging = ref(false)
const activityLog = ref([])
const generatedPaths = ref({})
const showWelcome = ref(localStorage.getItem('agent-video-welcome-read') !== '1')
const actionNotice = ref({
  type: 'info',
  title: language.value === 'zh' ? '先从这里开始' : 'Start here',
  message: language.value === 'zh'
    ? '点击右侧主按钮创建项目，然后拖入要处理的视频。每一步完成后，这里会直接告诉你下一步和生成位置。'
    : 'Use the primary button to create a project, then drop videos. This area will show the next step and generated locations.',
  path: '',
})

const mediaExtensions = new Set(['mp4', 'mov', 'mkv', 'avi', 'm4v', 'webm', 'mp3', 'wav', 'aac', 'm4a', 'flac', 'ogg', 'png', 'jpg', 'jpeg', 'webp', 'bmp'])

const messages = {
  zh: {
    appEyebrow: '二阶段工作流控制台',
    appTitle: '可编辑视频流水线',
    language: '语言',
    runtimeCheck: '运行环境检查',
    readyForRendering: '已满足渲染运行条件',
    checkBeforeDemo: '渲染前请检查 FFmpeg、ffprobe；ASR 为可选。',
    refresh: '刷新',
    ok: '正常',
    missing: '缺失',
    pipeline: '流程',
    workflowGuide: '操作顺序',
    nextStep: '下一步',
    stepCreate: '创建项目',
    stepCreateHint: '先创建一个本地项目文件夹。',
    stepScan: '导入素材',
    stepScanHint: '推荐把要处理的视频拖到网页里，只会处理拖入的文件。',
    stepTimeline: '生成时间线',
    stepTimelineHint: '根据脚本和素材生成剪辑结构。',
    stepTranscript: '生成字幕稿',
    stepTranscriptHint: '从时间线字幕生成可编辑文本。',
    stepRender: '渲染视频',
    stepRenderHint: '导出 MP4，需要安装 FFmpeg/ffprobe。',
    stepDone: '完成',
    stepCurrent: '当前',
    stepPending: '待处理',
    chooseFolderTip: '推荐拖拽选择要处理的文件；文件夹扫描只作为备用方式。',
    apiBase: 'API 地址',
    projectName: '项目名称',
    mediaFolder: '备用媒体文件夹',
    script: '脚本',
    create: '创建',
    scanFolder: '扫描文件夹',
    uploadSelected: '上传拖入素材',
    timeline: '时间线',
    transcript: '字幕稿',
    render: '渲染',
    runAll: '一键流程',
    dropTitle: '拖拽视频/音频/图片到这里',
    dropHint: '可一次拖多个文件。只处理这里列出的文件，不会处理整个文件夹。',
    chooseFiles: '选择文件',
    selectedFiles: '已选择文件',
    clearFiles: '清空',
    noSelectedFiles: '尚未选择文件。',
    importedHint: '素材已导入。下一步请点击上方主按钮生成时间线；如果脚本不合适，先改脚本再继续。',
    output: '输出',
    generatedResults: '生成结果',
    projectFolder: '项目文件夹',
    assetFile: '素材清单',
    timelineFile: '时间线文件',
    transcriptFile: '字幕稿文件',
    finalVideo: '最终视频',
    noGeneratedResults: '还没有生成文件。每完成一步，这里会显示保存位置。',
    locationHint: '这些路径在本机上，可按路径找到文件。',
    outputEmpty: '渲染后的 MP4 预览会显示在这里。',
    statusLabel: '状态',
    noOutput: '无输出',
    queueRender: '队列渲染',
    refreshJobs: '刷新任务',
    jobs: '任务',
    jobsMeta: '渲染、批量导出和 ASR 的任务记录。',
    queueBatchExport: '队列批量导出',
    queueAsr: '队列 ASR',
    noJobs: '暂无任务。',
    templates: '模板',
    templatesHelp: '决定最终视频尺寸。做短视频一般选「竖屏短视频」；横屏审核适合电脑预览；方形适合社交平台。',
    templateVertical: '竖屏短视频 1080x1920',
    templateHorizontal: '横屏审核 1920x1080',
    templateSquare: '方形社交 1080x1080',
    apply: '应用',
    batchExport: '批量导出',
    transcriptTools: '字幕工具',
    transcriptHelp: '普通用户先不用碰这里。这里用于识别真实语音、删除口头禅，或把字幕文字再调整一遍。',
    asrOptionalNotice: '真实 ASR 是可选功能：主流程已经能导出视频。只有想从声音重新识别字幕时才需要安装 ASR 包。',
    backendFetchError: '连接后端失败。请确认 start_agent_video.bat 启动窗口还开着；如果刚刚重启过，请刷新页面再试。',
    asrModelHelp: 'ASR 模型越大越准但越慢。默认 small 适合普通电脑先试用。',
    asrLanguageHelp: '语言可不填；中文可填 zh，英文可填 en。',
    asrModel: 'ASR 模型',
    asrLanguage: 'ASR 语言',
    asrLanguagePlaceholder: '可选，例如 zh 或 en',
    runRealAsr: '运行真实 ASR',
    wordsToRemove: '要删除的词',
    removeWords: '删除词',
    audioCutWords: '按音频剪词',
    words: '词',
    silenceTools: '静音工具',
    silenceHelp: '用于自动找出视频里的长时间安静片段。先完成渲染，再点检测静音。',
    noiseThreshold: '噪声阈值 dB',
    noiseThresholdHelp: '越小越严格。默认 -35 通常够用，不懂就别改。',
    minDuration: '最短时长秒',
    minDurationHelp: '静音超过多少秒才算一段。默认 0.4 秒。',
    detectSilence: '检测静音',
    removeSilence: '删除静音',
    silenceRanges: '静音区间',
    silenceRangesHelp: '检测出来的安静片段会显示在这里，确认后再删除。',
    silenceEmpty: '渲染后运行静音检测。',
    assets: '素材',
    assetsHelp: '这里显示当前项目实际会使用哪些文件。拖拽上传后，只会出现你选中的文件。',
    noAssets: '尚未导入素材。',
    unknown: '未知',
    segments: '片段',
    segmentsHelp: '这里是自动生成的剪辑片段和字幕。可以改文字、调整顺序，再保存。',
    noTimeline: '请先生成时间线。',
    up: '上移',
    down: '下移',
    save: '保存',
    saveRawTimeline: '保存原始时间线',
    saveOrder: '保存顺序',
    activity: '执行日志',
    noActivity: '暂无执行记录。点击按钮后这里会显示调用过程。',
    renderLog: '渲染日志',
    noRenderLog: '暂无渲染日志。',
    dependencyError: '{feature} 缺少依赖:\n{details}',
    dependencyConfirm: '{feature} 需要额外依赖才能运行:\n\n{details}\n\n请先安装/下载，然后再次点击这个按钮。',
    installFfmpeg: '\n  双击项目最外层的 install_ffmpeg.bat，然后重启 start_agent_video.bat。',
    installFfprobe: '\n  双击项目最外层的 install_ffmpeg.bat，然后重启 start_agent_video.bat。',
    installAsr: '\n  运行: python -m pip install -r backend\\requirements-asr.txt',
    labelsProjects: '项目目录',
    welcomeButton: '产品说明',
    welcomeTitle: '这是一个视频生产底座',
    welcomeIntro: '普通用户可以拖入视频，一步步生成时间线、字幕稿和最终 MP4；开发者和 Agent 也可以通过接口把它接进自己的自动化流程。',
    welcomeUseTitle: '你可以这样用',
    welcomeUse1: '单个项目：拖入一个或多个视频，按顶部主按钮往下走。',
    welcomeUse2: '批量生产：用模板、队列任务和批量导出，一次生成多种比例的视频。',
    welcomeUse3: '可编辑流程：时间线、字幕稿、素材清单都会保存成文件，方便人工检查和二次修改。',
    welcomePlatformTitle: '开放能力',
    welcomePlatform1: '开放：后端提供 API 和接口文档，不只依赖网页按钮。',
    welcomePlatform2: '可编排：创建项目、上传素材、生成时间线、渲染、批量导出都能拆开调用。',
    welcomePlatform3: '可接入：Codex、OpenClaw 或其它 Agent 可以读取接口文档后自动操作；业务系统也可以用 HTTP 请求接入。',
    welcomeApiHint: '接口文档地址',
    welcomeClose: '我已了解，开始使用',
  },
  en: {
    appEyebrow: 'Phase 2 Workflow Console',
    appTitle: 'Editable video pipeline',
    language: 'Language',
    runtimeCheck: 'Runtime Check',
    readyForRendering: 'Ready for rendering',
    checkBeforeDemo: 'Check FFmpeg, ffprobe; ASR is optional.',
    refresh: 'Refresh',
    ok: 'OK',
    missing: 'Missing',
    pipeline: 'Pipeline',
    workflowGuide: 'Workflow',
    nextStep: 'Next step',
    stepCreate: 'Create project',
    stepCreateHint: 'Create a local project folder first.',
    stepScan: 'Import assets',
    stepScanHint: 'Drag the exact files you want to process into the page.',
    stepTimeline: 'Generate timeline',
    stepTimelineHint: 'Build an edit structure from the script and assets.',
    stepTranscript: 'Create transcript',
    stepTranscriptHint: 'Generate editable transcript text from captions.',
    stepRender: 'Render video',
    stepRenderHint: 'Export MP4; requires FFmpeg/ffprobe.',
    stepDone: 'Done',
    stepCurrent: 'Current',
    stepPending: 'Pending',
    chooseFolderTip: 'Dragging files is recommended; folder scan is only a fallback.',
    apiBase: 'API Base',
    projectName: 'Project Name',
    mediaFolder: 'Fallback media folder',
    script: 'Script',
    create: 'Create',
    scanFolder: 'Scan Folder',
    uploadSelected: 'Upload Dropped Assets',
    timeline: 'Timeline',
    transcript: 'Transcript',
    render: 'Render',
    runAll: 'Run All',
    dropTitle: 'Drop videos, audio, or images here',
    dropHint: 'You can drop multiple files. Only listed files are processed, not the whole folder.',
    chooseFiles: 'Choose files',
    selectedFiles: 'Selected files',
    clearFiles: 'Clear',
    noSelectedFiles: 'No files selected yet.',
    importedHint: 'Assets imported. Next, click the main button above to generate the timeline. Edit the script first if needed.',
    output: 'Output',
    generatedResults: 'Generated Results',
    projectFolder: 'Project folder',
    assetFile: 'Asset list',
    timelineFile: 'Timeline file',
    transcriptFile: 'Transcript file',
    finalVideo: 'Final video',
    noGeneratedResults: 'No files generated yet. Completed steps will show file locations here.',
    locationHint: 'These are local paths on this machine.',
    outputEmpty: 'Rendered MP4 preview appears here.',
    statusLabel: 'Status',
    noOutput: 'no output',
    queueRender: 'Queue Render',
    refreshJobs: 'Refresh Jobs',
    jobs: 'Jobs',
    jobsMeta: 'Task records for render, batch export, and ASR.',
    queueBatchExport: 'Queue Batch Export',
    queueAsr: 'Queue ASR',
    noJobs: 'No jobs yet.',
    templates: 'Templates',
    templatesHelp: 'Controls final video size. Use Vertical Short for short videos, Horizontal Review for desktop preview, and Square Social for social posts.',
    templateVertical: 'Vertical short 1080x1920',
    templateHorizontal: 'Horizontal review 1920x1080',
    templateSquare: 'Square social 1080x1080',
    apply: 'Apply',
    batchExport: 'Batch Export',
    transcriptTools: 'Transcript Tools',
    transcriptHelp: 'Most users can skip this at first. Use it for real speech recognition, filler-word removal, or transcript cleanup.',
    asrOptionalNotice: 'Real ASR is optional: the main workflow can already export video. Install ASR only if you need speech-to-text from audio.',
    backendFetchError: 'Could not connect to the backend. Keep start_agent_video.bat running; refresh the page if it was restarted.',
    asrModelHelp: 'Larger ASR models are more accurate but slower. small is a good first choice.',
    asrLanguageHelp: 'Optional. Use zh for Chinese or en for English.',
    asrModel: 'ASR model',
    asrLanguage: 'ASR language',
    asrLanguagePlaceholder: 'optional, e.g. zh or en',
    runRealAsr: 'Run Real ASR',
    wordsToRemove: 'Words to remove',
    removeWords: 'Remove Words',
    audioCutWords: 'Audio Cut Words',
    words: 'words',
    silenceTools: 'Silence Tools',
    silenceHelp: 'Finds long quiet parts in the rendered video. Render first, then detect silence.',
    noiseThreshold: 'Noise threshold dB',
    noiseThresholdHelp: 'Lower is stricter. Keep -35 if unsure.',
    minDuration: 'Min duration seconds',
    minDurationHelp: 'How long silence must last before it counts. Default is 0.4s.',
    detectSilence: 'Detect Silence',
    removeSilence: 'Remove Silence',
    silenceRanges: 'Silence Ranges',
    silenceRangesHelp: 'Detected quiet ranges appear here. Review them before removing.',
    silenceEmpty: 'Run silence detection after rendering.',
    assets: 'Assets',
    assetsHelp: 'Shows the files this project will actually use. Drag upload only imports selected files.',
    noAssets: 'No assets imported.',
    unknown: 'unknown',
    segments: 'Segments',
    segmentsHelp: 'Generated edit segments and captions. You can edit text, reorder, then save.',
    noTimeline: 'Generate a timeline first.',
    up: 'Up',
    down: 'Down',
    save: 'Save',
    saveRawTimeline: 'Save Raw Timeline',
    saveOrder: 'Save Order',
    activity: 'Activity Log',
    noActivity: 'No activity yet. Button clicks and API calls will appear here.',
    renderLog: 'Render Log',
    noRenderLog: 'No render log yet.',
    dependencyError: '{feature} needs missing dependency:\n{details}',
    dependencyConfirm: '{feature} needs extra dependency before it can run:\n\n{details}\n\nInstall/download it first, then click this button again.',
    installFfmpeg: '\n  Run install_ffmpeg.bat in the project root, then restart start_agent_video.bat.',
    installFfprobe: '\n  Run install_ffmpeg.bat in the project root, then restart start_agent_video.bat.',
    installAsr: '\n  Run: python -m pip install -r backend\\requirements-asr.txt',
    labelsProjects: 'Projects',
    welcomeButton: 'Overview',
    welcomeTitle: 'An open video production base',
    welcomeIntro: 'Regular users can drop videos and generate timeline, transcript, and final MP4 step by step. Developers and agents can also connect through APIs.',
    welcomeUseTitle: 'What you can do',
    welcomeUse1: 'Single project: drop one or more videos, then follow the top primary button.',
    welcomeUse2: 'Batch production: use templates, queued jobs, and batch export to create multiple formats.',
    welcomeUse3: 'Editable workflow: asset lists, timelines, and transcripts are saved as files for review and later edits.',
    welcomePlatformTitle: 'Open platform',
    welcomePlatform1: 'Open: the backend exposes APIs and docs, not only web buttons.',
    welcomePlatform2: 'Composable: project creation, upload, timeline generation, rendering, and batch export can be called separately.',
    welcomePlatform3: 'Integrable: Codex, OpenClaw, or other agents can read the API docs and operate it; business systems can connect through HTTP requests.',
    welcomeApiHint: 'API docs',
    welcomeClose: 'I understand, start',
  },
}

function t(key, params = {}) {
  const template = messages[language.value]?.[key] ?? messages.en[key] ?? key
  return Object.entries(params).reduce((text, [name, value]) => text.replaceAll(`{${name}}`, value), template)
}

function setLanguage(value) {
  language.value = value
  localStorage.setItem('agent-video-language', value)
}

function openWelcome() {
  showWelcome.value = true
}

function closeWelcome() {
  showWelcome.value = false
  localStorage.setItem('agent-video-welcome-read', '1')
}

function setActionNotice(title, message, type = 'info', path = '') {
  actionNotice.value = { title, message, type, path }
}

function addLog(message, level = 'info') {
  const time = new Date().toLocaleTimeString()
  activityLog.value.unshift({ id: `${Date.now()}-${Math.random()}`, time, message, level })
  activityLog.value = activityLog.value.slice(0, 80)
}

const workflowSteps = computed(() => {
  const hasProject = Boolean(currentProject.value)
  const hasAssets = assets.value.length > 0 || selectedFiles.value.length > 0
  const hasTimeline = Boolean(timeline.value)
  const hasTranscript = Boolean(transcript.value)
  const hasRender = renderResult.value?.status === 'success'
  const steps = [
    { key: 'create', title: t('stepCreate'), hint: t('stepCreateHint'), done: hasProject },
    { key: 'scan', title: t('stepScan'), hint: t('stepScanHint'), done: assets.value.length > 0, blocked: !hasProject && selectedFiles.value.length === 0 },
    { key: 'timeline', title: t('stepTimeline'), hint: t('stepTimelineHint'), done: hasTimeline, blocked: !hasAssets },
    { key: 'transcript', title: t('stepTranscript'), hint: t('stepTranscriptHint'), done: hasTranscript, blocked: !hasTimeline },
    { key: 'render', title: t('stepRender'), hint: t('stepRenderHint'), done: hasRender, blocked: !hasTimeline },
  ]
  const current = steps.find((step) => !step.done && !step.blocked) || steps.find((step) => !step.done)
  return steps.map((step) => ({
    ...step,
    state: step.done ? 'done' : step === current ? 'current' : 'pending',
    stateLabel: step.done ? t('stepDone') : step === current ? t('stepCurrent') : t('stepPending'),
  }))
})

const nextWorkflowStep = computed(() => workflowSteps.value.find((step) => step.state === 'current') || null)

const outputUrl = computed(() => {
  if (!currentProject.value || renderResult.value?.status !== 'success') return ''
  return `${apiBase.value}/api/projects/${currentProject.value.id}/outputs/final.mp4?t=${Date.now()}`
})

const apiDocsUrl = computed(() => `${apiBase.value}/docs`)

const generatedItems = computed(() => {
  const items = []
  if (generatedPaths.value.project) items.push({ label: t('projectFolder'), path: generatedPaths.value.project })
  if (generatedPaths.value.assets) items.push({ label: t('assetFile'), path: generatedPaths.value.assets })
  if (generatedPaths.value.timeline) items.push({ label: t('timelineFile'), path: generatedPaths.value.timeline })
  if (generatedPaths.value.transcript) items.push({ label: t('transcriptFile'), path: generatedPaths.value.transcript })
  if (generatedPaths.value.finalVideo) items.push({ label: t('finalVideo'), path: generatedPaths.value.finalVideo })
  return items
})

const latestGeneratedItem = computed(() => generatedItems.value.at(-1) || null)

const primaryAction = computed(() => {
  if (!currentProject.value) {
    return {
      label: language.value === 'zh' ? '创建项目' : 'Create project',
      hint: t('stepCreateHint'),
      run: createProject,
      disabled: false,
    }
  }
  if (!assets.value.length) {
    return {
      label: selectedFiles.value.length
        ? language.value === 'zh' ? `上传 ${selectedFiles.value.length} 个素材` : `Upload ${selectedFiles.value.length} assets`
        : language.value === 'zh' ? '先拖入素材' : 'Drop files first',
      hint: selectedFiles.value.length ? t('stepScanHint') : t('dropHint'),
      run: selectedFiles.value.length ? uploadSelectedAssets : null,
      disabled: !selectedFiles.value.length,
    }
  }
  if (!timeline.value) {
    return {
      label: language.value === 'zh' ? '生成时间线' : 'Generate timeline',
      hint: t('stepTimelineHint'),
      run: generateTimeline,
      disabled: false,
    }
  }
  if (!transcript.value) {
    return {
      label: language.value === 'zh' ? '生成字幕稿' : 'Create transcript',
      hint: t('stepTranscriptHint'),
      run: createTranscript,
      disabled: false,
    }
  }
  if (renderResult.value?.status !== 'success') {
    return {
      label: language.value === 'zh' ? '渲染视频' : 'Render video',
      hint: t('stepRenderHint'),
      run: renderVideo,
      disabled: false,
    }
  }
  return {
    label: language.value === 'zh' ? '已完成，重新一键流程' : 'Done, run again',
    hint: language.value === 'zh' ? '可以继续调整片段或重新导出。' : 'You can edit segments or export again.',
    run: runFullDemo,
    disabled: false,
  }
})

async function runPrimaryAction() {
  if (busy.value) {
    setActionNotice(
      language.value === 'zh' ? '正在处理，请稍等' : 'Working, please wait',
      language.value === 'zh' ? '当前步骤还没完成，完成后这里会提示下一步。' : 'The current step is still running. The next step will appear here when it finishes.',
    )
    return
  }
  if (!primaryAction.value.run || primaryAction.value.disabled) {
    setActionNotice(
      language.value === 'zh' ? '还不能继续' : 'Not ready yet',
      !currentProject.value
        ? (language.value === 'zh' ? '请先创建项目。' : 'Create a project first.')
        : !assets.value.length
          ? (language.value === 'zh' ? '请先把要处理的视频拖到页面里的素材区域，或点击“选择文件”。' : 'Drop videos into the asset area first, or choose files.')
          : (language.value === 'zh' ? '请按当前任务提示补齐前一步。' : 'Complete the previous step shown in the current task.'),
      'warning',
    )
    return
  }
  await primaryAction.value.run()
}

async function request(path, options = {}) {
  const body = options.body
  const isFormData = body instanceof FormData
  const method = options.method || 'GET'
  let response
  try {
    response = await fetch(`${apiBase.value}${path}`, {
      headers: isFormData ? options.headers || {} : { 'Content-Type': 'application/json', ...(options.headers || {}) },
      ...options,
    })
  } catch (err) {
    const message = t('backendFetchError')
    addLog(message, 'error')
    throw new Error(message)
  }
  const payload = await response.json().catch(() => ({}))
  if (!response.ok) {
    addLog(payload.detail || response.statusText, 'error')
    throw new Error(payload.detail || response.statusText)
  }
  return payload
}

async function runStep(label, task) {
  busy.value = true
  error.value = ''
  status.value = label
  setActionNotice(
    label,
    language.value === 'zh' ? '正在处理，请不要关闭启动窗口。完成后这里会显示结果和下一步。' : 'Running. Keep the launcher window open. Results and the next step will appear here.',
  )
  addLog(label)
  try {
    const result = await task()
    addLog(language.value === 'zh' ? `${label} - 完成` : `${label} - ok`, 'success')
    return result
  } catch (err) {
    error.value = err.message || String(err)
    setActionNotice(
      language.value === 'zh' ? '这一步失败了' : 'This step failed',
      error.value,
      'error',
    )
    addLog(language.value === 'zh' ? `${label} - 失败：${error.value}` : `${label} - failed: ${error.value}`, 'error')
    throw err
  } finally {
    busy.value = false
  }
}

function ensureProject() {
  if (!currentProject.value) throw new Error('Create a project first')
}

async function loadTemplates() {
  templates.value = await runStep(language.value === 'zh' ? '正在加载模板' : 'Loading templates', () => request('/api/templates'))
}

async function loadSystemCheck() {
  systemStatus.value = await runStep(language.value === 'zh' ? '正在检查运行环境' : 'Checking runtime', () => request('/api/system/check'))
}

async function getSystemCheckForAction() {
  systemStatus.value = await request('/api/system/check')
  return systemStatus.value
}

async function requireRuntimeChecks(keys, featureName) {
  const result = await getSystemCheckForAction()
  const missing = keys.filter((key) => !result.checks?.[key]?.ok)
  if (!missing.length) return true

  const details = missing
    .map((key) => {
      const check = result.checks[key]
      return `${checkLabel(key)}: ${checkDetail(check) || 'missing'}${dependencyHint(key)}`
    })
    .join('\n')
  error.value = t('dependencyError', { feature: featureName, details })
  setActionNotice(
    language.value === 'zh' ? `${featureName} 还不能运行` : `${featureName} is not ready`,
    error.value,
    'error',
  )
  addLog(error.value, 'error')
  window.alert(t('dependencyConfirm', { feature: featureName, details }))
  return false
}

function acceptsMediaFile(file) {
  const extension = file.name.split('.').pop()?.toLowerCase()
  return Boolean(extension && mediaExtensions.has(extension))
}

function addFiles(fileList) {
  const incoming = Array.from(fileList).filter(acceptsMediaFile)
  if (!incoming.length) {
    setActionNotice(
      language.value === 'zh' ? '没有发现可用素材' : 'No usable media found',
      language.value === 'zh' ? '请拖入视频、音频或图片文件，例如 mp4、mov、mp3、wav、jpg、png。' : 'Drop video, audio, or image files such as mp4, mov, mp3, wav, jpg, or png.',
      'warning',
    )
    return
  }
  const seen = new Set(selectedFiles.value.map((file) => `${file.name}:${file.size}:${file.lastModified}`))
  const merged = [...selectedFiles.value]
  for (const file of incoming) {
    const key = `${file.name}:${file.size}:${file.lastModified}`
    if (!seen.has(key)) merged.push(file)
  }
  selectedFiles.value = merged
  setActionNotice(
    language.value === 'zh' ? `已选择 ${selectedFiles.value.length} 个素材` : `${selectedFiles.value.length} file(s) selected`,
    currentProject.value
      ? (language.value === 'zh' ? '下一步点击顶部主按钮上传这些素材。' : 'Next, click the primary button to upload these files.')
      : (language.value === 'zh' ? '下一步点击顶部主按钮创建项目，然后再上传素材。' : 'Next, click the primary button to create a project, then upload the files.'),
    'success',
  )
  addLog(`Selected ${selectedFiles.value.length} file(s)`)
}

function onDrop(event) {
  dragging.value = false
  addFiles(event.dataTransfer.files)
}

function onFileInput(event) {
  addFiles(event.target.files)
  event.target.value = ''
}

function removeSelectedFile(index) {
  selectedFiles.value.splice(index, 1)
}

function clearSelectedFiles() {
  selectedFiles.value = []
}

async function uploadSelectedAssets() {
  ensureProject()
  if (!selectedFiles.value.length) throw new Error('No files selected')
  const formData = new FormData()
  selectedFiles.value.forEach((file) => formData.append('files', file))
  const result = await runStep(language.value === 'zh' ? `正在上传 ${selectedFiles.value.length} 个素材` : `Uploading ${selectedFiles.value.length} file(s)`, () =>
    request(`/api/projects/${currentProject.value.id}/upload-assets`, {
      method: 'POST',
      body: formData,
    }),
  )
  assets.value = result.assets || []
  generatedPaths.value = { ...generatedPaths.value, assets: result.assetFile }
  status.value = language.value === 'zh' ? `已导入 ${assets.value.length} 个素材` : `Imported ${assets.value.length} assets`
  setActionNotice(
    language.value === 'zh' ? '素材导入完成' : 'Assets imported',
    language.value === 'zh' ? `已导入 ${assets.value.length} 个素材。下一步点击顶部主按钮“生成时间线”。` : `${assets.value.length} assets imported. Next, click the primary button to generate the timeline.`,
    'success',
    result.assetFile,
  )
  addLog(language.value === 'zh'
    ? `素材已导入：共 ${assets.value.length} 个。下一步点击“生成时间线”。素材清单保存到：${result.assetFile}`
    : `Assets imported: ${assets.value.length}. Next, generate the timeline. Asset list: ${result.assetFile}`,
    'success',
  )
}

async function loadJobs() {
  ensureProject()
  jobsList.value = await runStep(language.value === 'zh' ? '正在加载任务记录' : 'Loading jobs', () => request(`/api/projects/${currentProject.value.id}/jobs`))
}

async function createProject() {
  const project = await runStep(language.value === 'zh' ? '正在创建项目' : 'Creating project', () =>
    request('/api/projects', {
      method: 'POST',
      body: JSON.stringify({ name: projectName.value }),
    }),
  )
  currentProject.value = project
  assets.value = []
  timeline.value = null
  transcript.value = null
  jobsList.value = []
  renderResult.value = null
  batchResult.value = null
  silenceResult.value = null
  renderLog.value = ''
  generatedPaths.value = { project: project.path }
  status.value = language.value === 'zh' ? `项目已准备好：${project.id}` : `Project ready: ${project.id}`
  setActionNotice(
    language.value === 'zh' ? '项目创建完成' : 'Project created',
    selectedFiles.value.length
      ? (language.value === 'zh' ? '下一步点击顶部主按钮上传已选择的素材。' : 'Next, click the primary button to upload selected assets.')
      : (language.value === 'zh' ? '下一步把要处理的视频拖到素材区域。' : 'Next, drop videos into the asset area.'),
    'success',
    project.path,
  )
  addLog(language.value === 'zh'
    ? `项目已创建。项目文件夹：${project.path}。下一步拖入素材，或点击“上传拖入素材”。`
    : `Project created: ${project.path}. Next, drop files or upload selected assets.`,
    'success',
  )
  if (!templates.value.length) await loadTemplates()
}

async function scanAssets() {
  ensureProject()
  const result = await runStep(language.value === 'zh' ? '正在扫描文件夹' : 'Scanning media folder', () =>
    request(`/api/projects/${currentProject.value.id}/scan-assets`, {
      method: 'POST',
      body: JSON.stringify({ folder: mediaFolder.value }),
    }),
  )
  assets.value = result.assets || []
  generatedPaths.value = { ...generatedPaths.value, assets: result.assetFile }
  status.value = language.value === 'zh' ? `已扫描 ${assets.value.length} 个素材` : `Scanned ${assets.value.length} assets`
  setActionNotice(
    language.value === 'zh' ? '素材扫描完成' : 'Assets scanned',
    language.value === 'zh' ? `找到 ${assets.value.length} 个素材。下一步点击顶部主按钮“生成时间线”。` : `${assets.value.length} assets found. Next, click the primary button to generate the timeline.`,
    assets.value.length ? 'success' : 'warning',
    result.assetFile,
  )
  addLog(language.value === 'zh'
    ? `文件夹扫描完成：共 ${assets.value.length} 个素材。下一步点击“生成时间线”。素材清单：${result.assetFile}`
    : `Folder scanned: ${assets.value.length} assets. Next, generate timeline. Asset list: ${result.assetFile}`,
    'success',
  )
}

async function generateTimeline() {
  ensureProject()
  const result = await runStep(language.value === 'zh' ? '正在生成时间线' : 'Generating timeline', () =>
    request(`/api/projects/${currentProject.value.id}/generate-timeline`, {
      method: 'POST',
      body: JSON.stringify({ script: scriptText.value }),
    }),
  )
  timeline.value = result.timeline
  transcript.value = null
  generatedPaths.value = { ...generatedPaths.value, timeline: result.timelineFile }
  status.value = language.value === 'zh' ? `时间线已生成：${timeline.value.clips.length} 个片段` : `Timeline ready: ${timeline.value.clips.length} clips`
  setActionNotice(
    language.value === 'zh' ? '时间线生成完成' : 'Timeline generated',
    language.value === 'zh' ? `已生成 ${timeline.value.clips.length} 个剪辑片段。下一步点击顶部主按钮“生成字幕稿”。` : `${timeline.value.clips.length} clips generated. Next, click the primary button to create the transcript.`,
    'success',
    result.timelineFile,
  )
  addLog(language.value === 'zh'
    ? `时间线已生成：${timeline.value.clips.length} 个片段。下一步点击“生成字幕稿”。时间线文件：${result.timelineFile}`
    : `Timeline generated: ${timeline.value.clips.length} clips. Next, create transcript. Timeline file: ${result.timelineFile}`,
    'success',
  )
}

async function renderVideo() {
  ensureProject()
  if (!(await requireRuntimeChecks(['ffmpeg', 'ffprobe'], t('render')))) return false
  const result = await runStep(language.value === 'zh' ? '正在渲染 MP4' : 'Rendering MP4', () =>
    request(`/api/projects/${currentProject.value.id}/render`, {
      method: 'POST',
      body: JSON.stringify({}),
    }),
  )
  renderResult.value = result
  renderLog.value = result.log || ''
  if (result.output) generatedPaths.value = { ...generatedPaths.value, finalVideo: result.output }
  status.value = result.status === 'success'
    ? (language.value === 'zh' ? '渲染完成，最终视频已生成' : 'Render complete')
    : (language.value === 'zh' ? '渲染失败，请查看渲染日志' : 'Render failed')
  setActionNotice(
    result.status === 'success'
      ? (language.value === 'zh' ? '最终视频已生成' : 'Final video generated')
      : (language.value === 'zh' ? '渲染失败' : 'Render failed'),
    result.status === 'success'
      ? (language.value === 'zh' ? '可以在下方输出区预览，也可以按这里的路径找到 MP4 文件。' : 'Preview it in the output area below, or find the MP4 at this path.')
      : (language.value === 'zh' ? '请看页面底部渲染日志，或检查素材/FFmpeg。' : 'Check the render log at the bottom, or verify assets and FFmpeg.'),
    result.status === 'success' ? 'success' : 'error',
    result.output || '',
  )
  addLog(result.status === 'success'
    ? (language.value === 'zh' ? `最终视频已生成：${result.output}` : `Final video generated: ${result.output}`)
    : (language.value === 'zh' ? '渲染失败，请查看渲染日志。' : 'Render failed. Check render log.'),
    result.status === 'success' ? 'success' : 'error',
  )
  return result.status === 'success'
}

async function queueRenderJob() {
  ensureProject()
  if (!(await requireRuntimeChecks(['ffmpeg', 'ffprobe'], t('queueRender')))) return
  const job = await runStep(language.value === 'zh' ? '正在加入渲染任务' : 'Queueing render job', () =>
    request(`/api/projects/${currentProject.value.id}/jobs/render`, {
      method: 'POST',
      body: JSON.stringify({}),
    }),
  )
  await pollJob(job.id)
}

async function runFullDemo() {
  try {
    if (!currentProject.value) await createProject()
    if (selectedFiles.value.length) {
      await uploadSelectedAssets()
    } else if (!assets.value.length) {
      await scanAssets()
    }
    if (!assets.value.length) throw new Error('No usable media assets. Drop files or scan a folder first.')
    await generateTimeline()
    await createTranscript()
    const rendered = await renderVideo()
    if (!rendered) addLog(language.value === 'zh' ? '缺少必要依赖，已在渲染前停止。' : 'Stopped before render because required dependencies are missing.', 'error')
  } catch (err) {
    error.value = err.message || String(err)
  }
}

async function saveTimeline() {
  ensureProject()
  if (!timeline.value) throw new Error('No timeline to save')
  const result = await runStep(language.value === 'zh' ? '正在保存时间线' : 'Saving timeline', () =>
    request(`/api/projects/${currentProject.value.id}/timeline`, {
      method: 'PUT',
      body: JSON.stringify({ timeline: timeline.value }),
    }),
  )
  timeline.value = result.timeline
  status.value = language.value === 'zh' ? '时间线已保存' : 'Timeline saved'
}

async function createTranscript() {
  ensureProject()
  const result = await runStep(language.value === 'zh' ? '正在生成字幕稿' : 'Creating transcript', () =>
    request(`/api/projects/${currentProject.value.id}/transcript/from-timeline`, {
      method: 'POST',
      body: JSON.stringify({}),
    }),
  )
  transcript.value = result.transcript
  generatedPaths.value = { ...generatedPaths.value, transcript: result.transcriptFile }
  status.value = language.value === 'zh' ? `字幕稿已生成：${transcript.value.words.length} 个词` : `Transcript ready: ${transcript.value.words.length} words`
  setActionNotice(
    language.value === 'zh' ? '字幕稿生成完成' : 'Transcript created',
    language.value === 'zh' ? `字幕稿包含 ${transcript.value.words.length} 个词。下一步点击顶部主按钮“渲染视频”。` : `The transcript has ${transcript.value.words.length} words. Next, click the primary button to render video.`,
    'success',
    result.transcriptFile,
  )
  addLog(language.value === 'zh'
    ? `字幕稿已生成：${transcript.value.words.length} 个词。下一步点击“渲染视频”。字幕稿文件：${result.transcriptFile}`
    : `Transcript created: ${transcript.value.words.length} words. Next, render video. Transcript file: ${result.transcriptFile}`,
    'success',
  )
}

async function runRealAsr() {
  ensureProject()
  if (!(await requireRuntimeChecks(['fasterWhisper'], t('runRealAsr')))) return
  const result = await runStep('Running real ASR with faster-whisper', () =>
    request(`/api/projects/${currentProject.value.id}/asr/transcribe`, {
      method: 'POST',
      body: JSON.stringify({
        model_size: asrModelSize.value,
        device: 'cpu',
        compute_type: 'int8',
        language: asrLanguage.value || null,
      }),
    }),
  )
  transcript.value = result.transcript
  status.value = `ASR transcript ready: ${transcript.value.words.length} words`
}

async function checkAsrReady() {
  const result = await getSystemCheckForAction()
  const ok = Boolean(result.checks?.fasterWhisper?.ok)
  addLog(ok
    ? (language.value === 'zh' ? 'ASR 依赖已安装，可以运行真实 ASR。' : 'ASR dependency is installed.')
    : `${language.value === 'zh' ? 'ASR 依赖未安装。' : 'ASR dependency is missing.'}${dependencyHint('fasterWhisper')}`,
    ok ? 'success' : 'error',
  )
}

async function queueAsrJob() {
  ensureProject()
  if (!(await requireRuntimeChecks(['fasterWhisper'], t('queueAsr')))) return
  const job = await runStep('Queueing ASR job', () =>
    request(`/api/projects/${currentProject.value.id}/jobs/asr`, {
      method: 'POST',
      body: JSON.stringify({
        model_size: asrModelSize.value,
        device: 'cpu',
        compute_type: 'int8',
        language: asrLanguage.value || null,
      }),
    }),
  )
  await pollJob(job.id)
}

async function updateCaption(caption) {
  ensureProject()
  const result = await runStep('Updating caption through command API', () =>
    request(`/api/projects/${currentProject.value.id}/commands/update-caption`, {
      method: 'POST',
      body: JSON.stringify({ caption_id: caption.id, text: caption.text }),
    }),
  )
  timeline.value = result.timeline
  status.value = 'Caption updated'
}

async function applyTemplate() {
  ensureProject()
  const result = await runStep('Applying template', () =>
    request(`/api/projects/${currentProject.value.id}/commands/apply-template`, {
      method: 'POST',
      body: JSON.stringify({ template_id: selectedTemplate.value }),
    }),
  )
  timeline.value = result.timeline
  status.value = `Template applied: ${selectedTemplate.value}`
}

async function removeWords() {
  ensureProject()
  const words = removeWordsText.value.split(/\s+/).filter(Boolean)
  const result = await runStep('Removing words from captions', () =>
    request(`/api/projects/${currentProject.value.id}/commands/remove-words`, {
      method: 'POST',
      body: JSON.stringify({ words }),
    }),
  )
  timeline.value = result.timeline
  transcript.value = result.transcript
  status.value = `Removed words: ${words.join(', ')}`
}

async function removeTranscriptWords() {
  ensureProject()
  const words = removeWordsText.value.split(/\s+/).filter(Boolean)
  const result = await runStep('Cutting transcript words from audio timeline', () =>
    request(`/api/projects/${currentProject.value.id}/commands/remove-transcript-words`, {
      method: 'POST',
      body: JSON.stringify({ words, padding: 0.04 }),
    }),
  )
  timeline.value = result.timeline
  transcript.value = result.transcript
  silenceResult.value = { ranges: result.ranges || [] }
  status.value = `Audio-level word cuts: ${result.ranges.length} ranges`
}

async function batchExport() {
  ensureProject()
  if (!(await requireRuntimeChecks(['ffmpeg', 'ffprobe'], t('batchExport')))) return
  const result = await runStep('Batch exporting presets', () =>
    request(`/api/projects/${currentProject.value.id}/batch-export`, {
      method: 'POST',
      body: JSON.stringify({ template_ids: batchTemplateIds.value }),
    }),
  )
  batchResult.value = result
  status.value = 'Batch export complete'
}

async function queueBatchExportJob() {
  ensureProject()
  if (!(await requireRuntimeChecks(['ffmpeg', 'ffprobe'], t('queueBatchExport')))) return
  const job = await runStep('Queueing batch export job', () =>
    request(`/api/projects/${currentProject.value.id}/jobs/batch-export`, {
      method: 'POST',
      body: JSON.stringify({ template_ids: batchTemplateIds.value }),
    }),
  )
  await pollJob(job.id)
}

async function detectSilence() {
  ensureProject()
  if (!(await requireRuntimeChecks(['ffmpeg'], t('detectSilence')))) return
  const result = await runStep('Detecting silence from final output', () =>
    request(`/api/projects/${currentProject.value.id}/silence/detect`, {
      method: 'POST',
      body: JSON.stringify({
        noise_db: Number(silenceNoiseDb.value),
        min_duration: Number(silenceMinDuration.value),
      }),
    }),
  )
  silenceResult.value = result
  status.value = `Detected ${result.ranges.length} silence ranges`
}

async function removeSilence() {
  ensureProject()
  if (!silenceResult.value?.ranges && !(await requireRuntimeChecks(['ffmpeg'], t('removeSilence')))) return
  const result = await runStep('Removing detected silence from timeline', () =>
    request(`/api/projects/${currentProject.value.id}/commands/remove-silence`, {
      method: 'POST',
      body: JSON.stringify({
        ranges: silenceResult.value?.ranges ?? null,
        noise_db: Number(silenceNoiseDb.value),
        min_duration: Number(silenceMinDuration.value),
      }),
    }),
  )
  timeline.value = result.timeline
  transcript.value = result.transcript
  silenceResult.value = { ranges: result.ranges || [] }
  status.value = `Removed ${silenceResult.value.ranges.length} silence ranges`
}

async function reorderSegmentsFromCaptions() {
  ensureProject()
  if (!timeline.value) return
  const clipIds = timeline.value.clips.map((clip) => clip.id)
  const result = await runStep('Saving segment order through command API', () =>
    request(`/api/projects/${currentProject.value.id}/commands/reorder-segments`, {
      method: 'POST',
      body: JSON.stringify({ clip_ids: clipIds }),
    }),
  )
  timeline.value = result.timeline
  status.value = 'Segment order saved'
}

async function pollJob(jobId) {
  for (let attempt = 0; attempt < 30; attempt += 1) {
    const job = await request(`/api/projects/${currentProject.value.id}/jobs/${jobId}`)
    jobsList.value = [job, ...jobsList.value.filter((item) => item.id !== job.id)]
    if (['success', 'failed'].includes(job.status)) {
      status.value = `${job.type}: ${job.status}`
      return job
    }
    await new Promise((resolve) => setTimeout(resolve, 1000))
  }
  status.value = `Job still running: ${jobId}`
  return null
}

function moveSegment(index, direction) {
  const next = index + direction
  if (!timeline.value || next < 0 || next >= timeline.value.clips.length) return
  ;[timeline.value.clips[index], timeline.value.clips[next]] = [timeline.value.clips[next], timeline.value.clips[index]]
  ;[timeline.value.captions[index], timeline.value.captions[next]] = [timeline.value.captions[next], timeline.value.captions[index]]
}

function checkLabel(key) {
  const labels = {
    python: 'Python',
    projectsRoot: t('labelsProjects'),
    ffmpeg: 'FFmpeg',
    ffprobe: 'ffprobe',
    fasterWhisper: 'ASR',
  }
  return labels[key] || key
}

function checkDetail(check) {
  return check.version || check.resolved || check.path || check.message || ''
}

function dependencyHint(key) {
  const hints = {
    ffmpeg: t('installFfmpeg'),
    ffprobe: t('installFfprobe'),
    fasterWhisper: t('installAsr'),
  }
  return hints[key] || ''
}

function fileSize(size) {
  if (size > 1024 * 1024 * 1024) return `${(size / 1024 / 1024 / 1024).toFixed(2)} GB`
  if (size > 1024 * 1024) return `${(size / 1024 / 1024).toFixed(1)} MB`
  return `${Math.max(1, Math.round(size / 1024))} KB`
}

function templateLabel(template) {
  const labels = {
    vertical_short: t('templateVertical'),
    horizontal_review: t('templateHorizontal'),
    square_social: t('templateSquare'),
  }
  return labels[template.id] || template.name
}

onMounted(() => {
  loadSystemCheck().catch(() => {})
})
</script>

<template>
  <main class="shell">
    <div v-if="showWelcome" class="welcome-backdrop" role="dialog" aria-modal="true" :aria-label="t('welcomeTitle')">
      <section class="welcome-dialog">
        <div class="welcome-head">
          <p class="eyebrow">{{ t('welcomeButton') }}</p>
          <h2>{{ t('welcomeTitle') }}</h2>
          <p>{{ t('welcomeIntro') }}</p>
        </div>

        <div class="welcome-grid">
          <article>
            <h3>{{ t('welcomeUseTitle') }}</h3>
            <ul>
              <li>{{ t('welcomeUse1') }}</li>
              <li>{{ t('welcomeUse2') }}</li>
              <li>{{ t('welcomeUse3') }}</li>
            </ul>
          </article>
          <article>
            <h3>{{ t('welcomePlatformTitle') }}</h3>
            <ul>
              <li>{{ t('welcomePlatform1') }}</li>
              <li>{{ t('welcomePlatform2') }}</li>
              <li>{{ t('welcomePlatform3') }}</li>
            </ul>
          </article>
        </div>

        <div class="welcome-api">
          <strong>{{ t('welcomeApiHint') }}</strong>
          <a :href="apiDocsUrl" target="_blank" rel="noreferrer">{{ apiDocsUrl }}</a>
        </div>

        <div class="welcome-actions">
          <button class="primary" type="button" @click="closeWelcome">{{ t('welcomeClose') }}</button>
        </div>
      </section>
    </div>

    <section class="hero">
      <div>
        <p class="eyebrow">{{ t('appEyebrow') }}</p>
        <h1>{{ t('appTitle') }}</h1>
      </div>
      <div class="hero-tools">
        <button type="button" @click="openWelcome">{{ t('welcomeButton') }}</button>
        <label class="language-switch">
          {{ t('language') }}
          <select :value="language" @change="setLanguage($event.target.value)">
            <option value="zh">中文</option>
            <option value="en">English</option>
          </select>
        </label>
        <div class="status">
          <span :class="['dot', busy ? 'busy' : '']"></span>
          <strong>{{ status }}</strong>
        </div>
      </div>
    </section>

    <section v-if="error" class="error">{{ error }}</section>

    <section class="panel system-panel">
      <div>
        <h2>{{ t('runtimeCheck') }}</h2>
        <p class="meta">{{ systemStatus?.ready ? t('readyForRendering') : t('checkBeforeDemo') }}</p>
      </div>
      <button :disabled="busy" @click="loadSystemCheck">{{ t('refresh') }}</button>
      <ul v-if="systemStatus" class="check-list">
        <li v-for="(check, key) in systemStatus.checks" :key="key" :class="check.ok ? 'ok' : 'warn'">
          <strong>{{ checkLabel(key) }}</strong>
          <span>{{ check.ok ? t('ok') : t('missing') }}</span>
          <small>{{ checkDetail(check) }}</small>
        </li>
      </ul>
    </section>

    <section class="panel command-center">
      <div>
        <p class="eyebrow">{{ language === 'zh' ? '当前任务' : 'Current Task' }}</p>
        <h2>{{ nextWorkflowStep ? nextWorkflowStep.title : (language === 'zh' ? '流程已完成' : 'Workflow complete') }}</h2>
        <p class="meta">{{ primaryAction.hint }}</p>
        <div :class="['action-notice', actionNotice.type]">
          <strong>{{ actionNotice.title }}</strong>
          <span>{{ actionNotice.message }}</span>
          <small v-if="actionNotice.path">{{ actionNotice.path }}</small>
          <small v-else-if="latestGeneratedItem">{{ latestGeneratedItem.label }}: {{ latestGeneratedItem.path }}</small>
        </div>
      </div>
      <button class="primary command-button" :disabled="busy" @click="runPrimaryAction">
        {{ primaryAction.label }}
      </button>
    </section>

    <section class="grid">
      <div class="panel setup">
        <h2>{{ t('pipeline') }}</h2>
        <div class="workflow-guide">
          <div class="guide-head">
            <strong>{{ t('workflowGuide') }}</strong>
            <span v-if="nextWorkflowStep">{{ t('nextStep') }}: {{ nextWorkflowStep.title }}</span>
          </div>
          <ol>
            <li v-for="step in workflowSteps" :key="step.key" :class="step.state">
              <span>{{ step.title }}</span>
              <small>{{ step.stateLabel }} - {{ step.hint }}</small>
            </li>
          </ol>
          <p>{{ t('chooseFolderTip') }}</p>
        </div>

        <label>{{ t('projectName') }} <input v-model="projectName" /></label>

        <div
          :class="['drop-zone', dragging ? 'dragging' : '']"
          @dragover.prevent="dragging = true"
          @dragleave.prevent="dragging = false"
          @drop.prevent="onDrop"
        >
          <strong>{{ t('dropTitle') }}</strong>
          <span>{{ t('dropHint') }}</span>
          <label class="file-button">
            {{ t('chooseFiles') }}
            <input multiple type="file" accept="video/*,audio/*,image/*" @change="onFileInput" />
          </label>
        </div>

        <div class="selected-files">
          <div class="inline-head">
            <strong>{{ t('selectedFiles') }} ({{ selectedFiles.length }})</strong>
            <button v-if="selectedFiles.length" type="button" @click="clearSelectedFiles">{{ t('clearFiles') }}</button>
          </div>
          <div v-if="!selectedFiles.length" class="empty compact">{{ t('noSelectedFiles') }}</div>
          <ul v-else class="file-list">
            <li v-for="(file, index) in selectedFiles" :key="`${file.name}-${file.size}-${index}`">
              <span>{{ file.name }}</span>
              <small>{{ fileSize(file.size) }}</small>
              <button type="button" @click="removeSelectedFile(index)">x</button>
            </li>
          </ul>
        </div>

        <div v-if="assets.length" class="next-hint">
          <strong>{{ language === 'zh' ? '素材已准备好' : 'Assets ready' }}</strong>
          <span>{{ t('importedHint') }}</span>
        </div>

        <details class="minor-settings">
          <summary>{{ language === 'zh' ? '备用设置' : 'Fallback settings' }}</summary>
          <label>{{ t('apiBase') }} <input v-model="apiBase" /></label>
          <label>{{ t('mediaFolder') }} <input v-model="mediaFolder" /></label>
          <button :disabled="busy || !currentProject" @click="scanAssets">{{ t('scanFolder') }}</button>
        </details>
        <label>{{ t('script') }} <textarea v-model="scriptText" rows="7"></textarea></label>
        <div class="actions">
          <button :disabled="busy" :title="t('stepCreateHint')" @click="createProject">{{ t('create') }}</button>
          <button :disabled="busy || !currentProject || !selectedFiles.length" :title="t('stepScanHint')" @click="uploadSelectedAssets">{{ t('uploadSelected') }}</button>
          <button :disabled="busy || !currentProject" :title="t('stepTimelineHint')" @click="generateTimeline">{{ t('timeline') }}</button>
          <button :disabled="busy || !timeline" :title="t('stepTranscriptHint')" @click="createTranscript">{{ t('transcript') }}</button>
          <button :disabled="busy || !timeline" :title="t('stepRenderHint')" @click="renderVideo">{{ t('render') }}</button>
          <button class="primary" :disabled="busy" :title="t('chooseFolderTip')" @click="runFullDemo">{{ t('runAll') }}</button>
        </div>
      </div>

      <div class="panel output">
        <h2>{{ t('output') }}</h2>
        <video v-if="outputUrl" :src="outputUrl" controls></video>
        <div v-else class="empty">{{ t('outputEmpty') }}</div>
        <p v-if="renderResult" class="meta">{{ t('statusLabel') }}: {{ renderResult.status }} - {{ renderResult.output || t('noOutput') }}</p>
        <div class="generated-results">
          <h2>{{ t('generatedResults') }}</h2>
          <p class="module-help">{{ t('locationHint') }}</p>
          <div v-if="!generatedItems.length" class="empty compact">{{ t('noGeneratedResults') }}</div>
          <ul v-else class="result-list">
            <li v-for="item in generatedItems" :key="item.label">
              <strong>{{ item.label }}</strong>
              <span>{{ item.path }}</span>
            </li>
          </ul>
        </div>
        <div class="actions job-actions">
          <button :disabled="busy || !timeline" @click="queueRenderJob">{{ t('queueRender') }}</button>
          <button :disabled="busy || !currentProject" @click="loadJobs">{{ t('refreshJobs') }}</button>
        </div>
        <div class="inline-log">
          <h2>{{ t('activity') }}</h2>
          <div v-if="!activityLog.length" class="empty compact">{{ t('noActivity') }}</div>
          <ul v-else class="activity-list compact-log">
            <li v-for="item in activityLog.slice(0, 8)" :key="item.id" :class="item.level">
              <small>{{ item.time }}</small>
              <span>{{ item.message }}</span>
            </li>
          </ul>
        </div>
      </div>
    </section>

    <details class="advanced-panel">
      <summary>{{ language === 'zh' ? '高级任务和批量处理' : 'Advanced jobs and batch tools' }}</summary>
      <div class="jobs-panel">
        <div>
          <h2>{{ t('jobs') }}</h2>
          <p class="meta">{{ t('jobsMeta') }}</p>
        </div>
        <div class="actions">
          <button :disabled="busy || !timeline" @click="queueBatchExportJob">{{ t('queueBatchExport') }}</button>
          <button :disabled="busy || !renderResult" @click="queueAsrJob">{{ t('queueAsr') }}</button>
        </div>
        <ul v-if="jobsList.length" class="asset-list">
          <li v-for="job in jobsList" :key="job.id">
            <strong>{{ job.type }} - {{ job.status }}</strong>
            <span>{{ job.id }}</span>
            <small>{{ job.error || job.updatedAt }}</small>
          </li>
        </ul>
        <div v-else class="empty compact">{{ t('noJobs') }}</div>
      </div>
    </details>

    <details class="advanced-panel">
      <summary>{{ language === 'zh' ? '模板、字幕和静音工具' : 'Templates, transcript, and silence tools' }}</summary>
      <section class="grid lower advanced-grid">
      <div class="panel">
        <h2>{{ t('templates') }}</h2>
        <p class="module-help">{{ t('templatesHelp') }}</p>
        <div class="inline">
          <select v-model="selectedTemplate">
            <option v-for="template in templates" :key="template.id" :value="template.id">{{ templateLabel(template) }}</option>
          </select>
          <button :disabled="busy || !timeline" @click="applyTemplate">{{ t('apply') }}</button>
        </div>
        <div class="inline">
          <button :disabled="busy || !timeline" @click="batchExport">{{ t('batchExport') }}</button>
        </div>
        <ul v-if="batchResult" class="asset-list">
          <li v-for="item in batchResult.results" :key="item.templateId">
            <strong>{{ item.templateId }}</strong>
            <span>{{ item.status }} - {{ item.output || t('noOutput') }}</span>
          </li>
        </ul>
      </div>

      <div class="panel">
        <h2>{{ t('transcriptTools') }}</h2>
        <p class="module-help">{{ t('transcriptHelp') }}</p>
        <p class="soft-warning">{{ t('asrOptionalNotice') }}</p>
        <label>
          {{ t('asrModel') }}
          <select v-model="asrModelSize">
            <option value="small">{{ language === 'zh' ? 'small - 推荐，速度和准确率平衡' : 'small - recommended balance' }}</option>
            <option value="base">{{ language === 'zh' ? 'base - 更快，准确率低一些' : 'base - faster, less accurate' }}</option>
            <option value="medium">{{ language === 'zh' ? 'medium - 更准，但更慢' : 'medium - more accurate, slower' }}</option>
          </select>
        </label>
        <p class="field-help">{{ t('asrModelHelp') }}</p>
        <label>{{ t('asrLanguage') }} <input v-model="asrLanguage" :placeholder="t('asrLanguagePlaceholder')" /></label>
        <p class="field-help">{{ t('asrLanguageHelp') }}</p>
        <button :disabled="busy" @click="checkAsrReady">{{ language === 'zh' ? '检查 ASR 是否可用' : 'Check ASR availability' }}</button>
        <button :disabled="busy || !renderResult" @click="runRealAsr">{{ t('runRealAsr') }}</button>
        <label>{{ t('wordsToRemove') }} <input v-model="removeWordsText" /></label>
        <button :disabled="busy || !timeline" @click="removeWords">{{ t('removeWords') }}</button>
        <button :disabled="busy || !timeline || !transcript" @click="removeTranscriptWords">{{ t('audioCutWords') }}</button>
        <div v-if="transcript" class="transcript">
          <strong>{{ transcript.source }} - {{ transcript.words.length }} {{ t('words') }}</strong>
          <p>{{ transcript.segments.map((segment) => segment.text).join(' ') }}</p>
        </div>
      </div>
      </section>

      <section class="grid lower advanced-grid">
      <div class="panel">
        <h2>{{ t('silenceTools') }}</h2>
        <p class="module-help">{{ t('silenceHelp') }}</p>
        <label>{{ t('noiseThreshold') }} <input v-model="silenceNoiseDb" type="number" /></label>
        <p class="field-help">{{ t('noiseThresholdHelp') }}</p>
        <label>{{ t('minDuration') }} <input v-model="silenceMinDuration" type="number" step="0.1" /></label>
        <p class="field-help">{{ t('minDurationHelp') }}</p>
        <div class="actions">
          <button :disabled="busy || !renderResult" @click="detectSilence">{{ t('detectSilence') }}</button>
          <button :disabled="busy || !timeline" @click="removeSilence">{{ t('removeSilence') }}</button>
        </div>
      </div>

      <div class="panel">
        <h2>{{ t('silenceRanges') }}</h2>
        <p class="module-help">{{ t('silenceRangesHelp') }}</p>
        <div v-if="!silenceResult" class="empty">{{ t('silenceEmpty') }}</div>
        <ul v-else class="asset-list">
          <li v-for="(range, index) in silenceResult.ranges" :key="index">
            <strong>{{ index + 1 }}</strong>
            <span>{{ range.start }}s - {{ range.end }}s</span>
          </li>
        </ul>
      </div>
      </section>
    </details>

    <details class="advanced-panel">
      <summary>{{ language === 'zh' ? '查看素材和片段明细' : 'Review assets and segments' }}</summary>
      <section class="grid lower advanced-grid">
      <div class="panel">
        <h2>{{ t('assets') }}</h2>
        <p class="module-help">{{ t('assetsHelp') }}</p>
        <div v-if="!assets.length" class="empty">{{ t('noAssets') }}</div>
        <ul class="asset-list">
          <li v-for="asset in assets" :key="asset.id">
            <strong>{{ asset.type }}</strong>
            <span>{{ asset.path }}</span>
            <small>{{ asset.duration ?? t('unknown') }}s - {{ asset.width ?? '-' }}x{{ asset.height ?? '-' }}</small>
            <em v-if="asset.probeError">{{ asset.probeError }}</em>
          </li>
        </ul>
      </div>

      <div class="panel">
        <h2>{{ t('segments') }}</h2>
        <p class="module-help">{{ t('segmentsHelp') }}</p>
        <div v-if="!timeline" class="empty">{{ t('noTimeline') }}</div>
        <div v-else class="timeline">
          <article v-for="(caption, index) in timeline.captions" :key="caption.id" class="segment">
            <div>
              <strong>{{ index + 1 }} - {{ caption.start }}s / {{ caption.duration }}s</strong>
              <textarea v-model="caption.text" rows="2"></textarea>
            </div>
            <div class="segment-actions">
              <button @click="moveSegment(index, -1)">{{ t('up') }}</button>
              <button @click="moveSegment(index, 1)">{{ t('down') }}</button>
              <button @click="updateCaption(caption)">{{ t('save') }}</button>
            </div>
          </article>
          <div class="actions">
            <button :disabled="busy" @click="saveTimeline">{{ t('saveRawTimeline') }}</button>
            <button :disabled="busy" @click="reorderSegmentsFromCaptions">{{ t('saveOrder') }}</button>
          </div>
        </div>
      </div>
      </section>
    </details>

    <section class="panel log-panel">
      <h2>{{ t('renderLog') }}</h2>
      <pre>{{ renderLog || t('noRenderLog') }}</pre>
    </section>
  </main>
</template>
