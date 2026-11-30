<template>
  <el-dialog
    :model-value="modelValue"
    width="520px"
    :close-on-click-modal="false"
    @update:model-value="(v) => emit('update:modelValue', v)"
    @open="onOpen"
  >
    <template #header>
      <div class="dlg-head">
        <div class="dlg-icon">
          <el-icon><Calendar /></el-icon>
        </div>
        <div>
          <h3>预约{{ equipment ? '设备' : '会议室' }}</h3>
          <p>{{ lab?.name || '' }}</p>
        </div>
      </div>
    </template>

    <div class="summary">
      <div class="summary-item">
        <span>位置</span>
        <strong>{{ lab?.location || '—' }}</strong>
      </div>
      <div class="summary-item">
        <span>开放时间</span>
        <strong>{{ lab?.open_time || '—' }} - {{ lab?.close_time || '—' }}</strong>
      </div>
      <div class="summary-item" v-if="equipment">
        <span>设备</span>
        <strong>{{ equipment.name }}（{{ equipment.spec || '无型号' }}）</strong>
      </div>
    </div>

    <el-form ref="formRef" :model="form" :rules="rules" label-position="top">
      <el-form-item label="预约日期" prop="date">
        <el-date-picker
          v-model="form.date"
          type="date"
          placeholder="选择日期"
          value-format="YYYY-MM-DD"
          :disabled-date="disabledDate"
          style="width: 100%"
        />
      </el-form-item>

      <div class="time-row">
        <el-form-item label="开始时间" prop="start_time">
          <el-time-select
            v-model="form.start_time"
            :start="openTime"
            :end="closeTime"
            step="00:30"
            placeholder="开始"
            style="width: 100%"
          />
        </el-form-item>

        <el-form-item label="结束时间" prop="end_time">
          <el-time-select
            v-model="form.end_time"
            :start="openTime"
            :end="closeTime"
            step="00:30"
            placeholder="结束"
            style="width: 100%"
          />
        </el-form-item>
      </div>

      <el-form-item v-if="!equipment" label="使用设备（可不选）">
        <el-select
          v-model="form.equipment_id"
          placeholder="只预约会议室则留空"
          clearable
          style="width: 100%"
          :loading="equipmentLoading"
        >
          <el-option
            v-for="item in equipments"
            :key="item.id"
            :label="`${item.name}${item.spec ? ' · ' + item.spec : ''}`"
            :value="item.id"
            :disabled="item.status !== 1"
          >
            <span>{{ item.name }}</span>
            <span class="opt-tip" v-if="item.status !== 1">维修中</span>
          </el-option>
        </el-select>
      </el-form-item>

      <el-form-item label="备注">
        <el-input
          v-model="form.remark"
          type="textarea"
          :rows="2"
          maxlength="100"
          show-word-limit
          placeholder="例如：需要用投影仪演示"
        />
      </el-form-item>
    </el-form>

    <p class="hint">
      <el-icon><InfoFilled /></el-icon>
      提交后为「待审核」状态，管理员通过后方可使用。
    </p>

    <template #footer>
      <el-button @click="close">取消</el-button>
      <el-button type="primary" :loading="submitting" @click="onSubmit">
        提交预约
      </el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'

import { createReservationApi } from '@/api/reservation'
import { getEquipmentListApi } from '@/api/equipment'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  lab: { type: Object, default: null },
  equipment: { type: Object, default: null }
})

const emit = defineEmits(['update:modelValue', 'success'])

const formRef = ref()
const submitting = ref(false)
const equipmentLoading = ref(false)
const equipments = ref([])

const form = reactive({
  date: '',
  start_time: '',
  end_time: '',
  equipment_id: null,
  remark: ''
})

const openTime = computed(() => props.lab?.open_time || '08:00')
const closeTime = computed(() => props.lab?.close_time || '22:00')

function disabledDate(date) {
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  return date.getTime() < today.getTime()
}

function validateEnd(rule, value, callback) {
  if (!value) return callback()
  if (form.start_time && value <= form.start_time) {
    return callback(new Error('结束时间必须晚于开始时间'))
  }
  callback()
}

const rules = {
  date: [{ required: true, message: '请选择预约日期', trigger: 'change' }],
  start_time: [{ required: true, message: '请选择开始时间', trigger: 'change' }],
  end_time: [
    { required: true, message: '请选择结束时间', trigger: 'change' },
    { validator: validateEnd, trigger: 'change' }
  ]
}

// 改了开始时间，重新校验结束时间
watch(
  () => form.start_time,
  () => {
    if (form.end_time) formRef.value?.validateField('end_time').catch(() => {})
  }
)

async function loadEquipments() {
  if (props.equipment || !props.lab?.id) return

  equipmentLoading.value = true
  try {
    const res = await getEquipmentListApi({
      page: 1,
      page_size: 100,
      lab_id: props.lab.id
    })
    equipments.value = res.data.list || []
  } finally {
    equipmentLoading.value = false
  }
}

function onOpen() {
  form.date = ''
  form.start_time = ''
  form.end_time = ''
  form.equipment_id = props.equipment?.id ?? null
  form.remark = ''
  formRef.value?.clearValidate()
  loadEquipments()
}

function close() {
  emit('update:modelValue', false)
}

async function onSubmit() {
  try {
    await formRef.value.validate()
  } catch {
    return
  }

  submitting.value = true
  try {
    await createReservationApi({
      lab_id: props.lab.id,
      equipment_id: form.equipment_id || null,
      date: form.date,
      start_time: form.start_time,
      end_time: form.end_time,
      remark: form.remark || null
    })
    ElMessage.success('预约已提交，等待管理员审核')
    emit('success')
    close()
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped>
.dlg-head {
  display: flex;
  align-items: center;
  gap: 12px;
}

.dlg-icon {
  width: 40px;
  height: 40px;
  display: grid;
  place-items: center;
  border-radius: 12px;
  color: #fff;
  font-size: 19px;
  background: linear-gradient(135deg, var(--brand-600), var(--accent));
}

.dlg-head h3 {
  margin: 0;
  font-size: 16px;
}

.dlg-head p {
  margin: 2px 0 0;
  font-size: 12.5px;
  color: var(--ink-500);
}

.summary {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
  padding: 12px 14px;
  margin-bottom: 18px;
  border-radius: 12px;
  background: #f8fafc;
  border: 1px solid var(--ink-100);
}

.summary-item {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.summary-item:last-child:nth-child(odd) {
  grid-column: span 2;
}

.summary-item span {
  font-size: 11.5px;
  color: var(--ink-400);
}

.summary-item strong {
  font-size: 13px;
  color: var(--ink-700);
}

.time-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.opt-tip {
  float: right;
  color: var(--danger);
  font-size: 12px;
}

.hint {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 4px 0 0;
  font-size: 12px;
  color: var(--ink-400);
}
</style>
