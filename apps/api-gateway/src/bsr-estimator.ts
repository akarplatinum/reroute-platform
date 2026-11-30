/**
 * BSR Estimation Engine
 * 
 * Implements power-law formula for Amazon Best Sellers Rank to monthly sales estimation
 * Formula: Monthly Sales ≈ coefficient × 8900 × BSR^(-0.75)
 * 
 * Based on research from Keepa, Helium 10, and academic studies
 */

import type { Env, BSRCoefficient, BSREstimation } from './types';

export class BSREstimator {
  private env: Env;
  private coefficientCache: Map<string, BSRCoefficient> = new Map();
  private cacheExpiry: number = 3600000; // 1 hour

  constructor(env: Env) {
    this.env = env;
  }

  /**
   * Estimate monthly sales from BSR
   */
  async estimateSales(
    bsr: number,
    category: string,
    priceCents?: number,
    domain: string = 'amazon.com'
  ): Promise<BSREstimation> {
    if (!bsr || bsr < 1) {
      return this.createFailedEstimation('Invalid BSR');
    }

    // Get category coefficient
    const coeff = await this.getCategoryCoefficient(category, domain);
    
    // Power law calculation
    const baseCoefficient = parseFloat(this.env.BSR_BASE_COEFFICIENT) || 8900;
    const exponent = coeff.exponent;
    const categoryMultiplier = coeff.coefficient;

    // Formula: Monthly Sales = categoryCoeff × 8900 × BSR^(-0.75)
    const estimatedMonthlySales = Math.round(
      categoryMultiplier * baseCoefficient * Math.pow(bsr, exponent)
    );

    // Calculate revenue if price provided
    let estimatedMonthlyRevenueCents = 0;
    if (priceCents && priceCents > 0) {
      estimatedMonthlyRevenueCents = estimatedMonthlySales * priceCents;
    }

    // Calculate confidence based on BSR range
    const confidence = this.calculateConfidence(bsr, coeff.calibration_confidence);

    return {
      estimated_monthly_sales: Math.max(0, estimatedMonthlySales),
      estimated_monthly_revenue_cents: estimatedMonthlyRevenueCents,
      confidence,
      method: 'bsr_power_law',
      details: {
        bsr,
        category,
        coefficient: categoryMultiplier,
        exponent,
        price_cents: priceCents,
      },
    };
  }

  /**
   * Batch estimate multiple ASINs
   */
  async estimateBatch(items: Array<{
    asin: string;
    bsr: number;
    category: string;
    price_cents?: number;
  }>): Promise<Map<string, BSREstimation>> {
    const results = new Map<string, BSREstimation>();

    for (const item of items) {
      const estimation = await this.estimateSales(
        item.bsr,
        item.category,
        item.price_cents
      );
      results.set(item.asin, estimation);
    }

    return results;
  }

  /**
   * Get category coefficient from DB (with caching)
   */
  private async getCategoryCoefficient(
    category: string,
    domain: string = 'amazon.com'
  ): Promise<BSRCoefficient> {
    const cacheKey = `${domain}:${category}`;
    
    // Check cache
    if (this.coefficientCache.has(cacheKey)) {
      return this.coefficientCache.get(cacheKey)!;
    }

    // Query database
    const result = await this.env.DB.prepare(
      'SELECT * FROM bsr_coefficients WHERE category_id = ? AND domain = ? LIMIT 1'
    )
      .bind(this.normalizeCategoryId(category), domain)
      .first<BSRCoefficient>();

    if (result) {
      this.coefficientCache.set(cacheKey, result);
      return result;
    }

    // Fallback to generic category
    const fallback = await this.env.DB.prepare(
      'SELECT * FROM bsr_coefficients WHERE category_id = ? LIMIT 1'
    )
      .bind('home-kitchen') // Most common category as fallback
      .first<BSRCoefficient>();

    if (fallback) {
      this.coefficientCache.set(cacheKey, fallback);
      return fallback;
    }

    // Ultimate fallback - return default
    return this.getDefaultCoefficient(category);
  }

  /**
   * Calculate confidence score based on BSR range
   * 
   * BSR Range    | Accuracy
   * -------------|----------
   * 1-100        | ±25-40%  → 0.65 confidence
   * 100-1,000    | ±20-30%  → 0.75 confidence
   * 1K-500K      | ±15-25%  → 0.85 confidence (best)
   * 500K-1M      | ±50%+    → 0.50 confidence
   * >1M          | Useless  → 0.20 confidence
   */
  private calculateConfidence(bsr: number, baseConfidence: number): number {
    let rangeConfidence: number;

    if (bsr <= 100) {
      rangeConfidence = 0.65;
    } else if (bsr <= 1000) {
      rangeConfidence = 0.75;
    } else if (bsr <= 500000) {
      rangeConfidence = 0.85; // Sweet spot
    } else if (bsr <= 1000000) {
      rangeConfidence = 0.50;
    } else {
      rangeConfidence = 0.20; // Very unreliable
    }

    // Combine with category calibration confidence
    return Math.round((rangeConfidence * 0.7 + baseConfidence * 0.3) * 100) / 100;
  }

  /**
   * Normalize category name to category_id
   */
  private normalizeCategoryId(category: string): string {
    const normalized = category
      .toLowerCase()
      .replace(/[^\w\s-]/g, '')
      .replace(/\s+/g, '-')
      .replace(/^-+|-+$/g, '');

    // Map common variations
    const mappings: Record<string, string> = {
      'home-and-kitchen': 'home-kitchen',
      'home-garden': 'home-kitchen',
      'clothing-shoes-jewelry': 'clothing',
      'clothing-shoes-accessories': 'clothing',
      'toys-games': 'toys-games',
      'pet-supplies': 'pet-supplies',
      'sports-outdoors': 'sports-outdoors',
      'beauty-personal-care': 'beauty',
      'health-household': 'health-household',
      'tools-home-improvement': 'tools-home-improvement',
      'grocery-gourmet-food': 'grocery-gourmet',
      'musical-instruments': 'music',
    };

    return mappings[normalized] || normalized;
  }

  /**
   * Get default coefficient if DB lookup fails
   */
  private getDefaultCoefficient(category: string): BSRCoefficient {
    return {
      category_id: this.normalizeCategoryId(category),
      category_name: category,
      domain: 'amazon.com',
      coefficient: 2.0,
      exponent: -0.75,
      total_products: null,
      avg_sales_top_100: null,
      calibration_date: null,
      calibration_confidence: 0.75,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    };
  }

  /**
   * Create failed estimation result
   */
  private createFailedEstimation(reason: string): BSREstimation {
    return {
      estimated_monthly_sales: 0,
      estimated_monthly_revenue_cents: 0,
      confidence: 0,
      method: 'failed',
      details: {
        bsr: 0,
        category: 'unknown',
        coefficient: 0,
        exponent: 0,
      },
    };
  }

  /**
   * Reverse calculation: estimate BSR from known sales
   * Useful for validating calibration
   */
  estimateBSRFromSales(
    monthlySales: number,
    category: string,
    domain: string = 'amazon.com'
  ): number {
    // This is not async for simplicity - uses default coefficients
    const coeff = this.getDefaultCoefficient(category);
    const baseCoefficient = parseFloat(this.env.BSR_BASE_COEFFICIENT) || 8900;

    // Solve for BSR: BSR = (Sales / (coeff × 8900))^(1/exponent)
    const bsr = Math.pow(
      monthlySales / (coeff.coefficient * baseCoefficient),
      1 / coeff.exponent
    );

    return Math.round(bsr);
  }

  /**
   * Calculate sales velocity (daily sales) from monthly
   */
  dailySalesFromMonthly(monthlySales: number): number {
    return Math.round(monthlySales / 30);
  }

  /**
   * Estimate review-to-sales ratio and validate BSR estimation
   * Amazon products typically get 1 review per 50-100 sales
   */
  validateWithReviews(
    estimatedMonthlySales: number,
    reviewCount: number,
    productAgeMonths: number
  ): {
    isPlausible: boolean;
    reviewRate: number;
    expectedReviews: number;
    confidence: number;
  } {
    if (productAgeMonths < 1 || reviewCount < 1) {
      return {
        isPlausible: true,
        reviewRate: 0,
        expectedReviews: 0,
        confidence: 0.5,
      };
    }

    const totalEstimatedSales = estimatedMonthlySales * productAgeMonths;
    const reviewRate = totalEstimatedSales / reviewCount;

    // Typical review rate: 1 per 50-100 sales (1-2%)
    // Plausible range: 1 per 20-200 sales
    const isPlausible = reviewRate >= 20 && reviewRate <= 200;

    const expectedReviews = totalEstimatedSales / 75; // 1.33% rate (middle of range)

    // Confidence adjustment based on review validation
    let confidence = 0.75;
    if (reviewRate < 20) {
      confidence = 0.5; // Too many reviews for sales estimate
    } else if (reviewRate > 200) {
      confidence = 0.6; // Too few reviews for sales estimate
    } else if (reviewRate >= 50 && reviewRate <= 100) {
      confidence = 0.9; // Perfect range
    }

    return {
      isPlausible,
      reviewRate,
      expectedReviews: Math.round(expectedReviews),
      confidence,
    };
  }
}

/**
 * Category coefficient management utilities
 */
export class CategoryManager {
  constructor(private env: Env) {}

  /**
   * Update category coefficient (for calibration)
   */
  async updateCoefficient(
    categoryId: string,
    coefficient: number,
    exponent: number,
    confidence: number = 0.8
  ): Promise<void> {
    await this.env.DB.prepare(
      `UPDATE bsr_coefficients 
       SET coefficient = ?, exponent = ?, calibration_confidence = ?, 
           calibration_date = CURRENT_DATE, updated_at = CURRENT_TIMESTAMP
       WHERE category_id = ?`
    )
      .bind(coefficient, exponent, confidence, categoryId)
      .run();
  }

  /**
   * Get all category coefficients
   */
  async getAllCoefficients(): Promise<BSRCoefficient[]> {
    const result = await this.env.DB.prepare(
      'SELECT * FROM bsr_coefficients ORDER BY category_name'
    ).all<BSRCoefficient>();

    return result.results || [];
  }

  /**
   * Calibrate coefficient using known data points
   */
  async calibrateCategory(
    categoryId: string,
    dataPoints: Array<{ bsr: number; actualSales: number }>
  ): Promise<{ coefficient: number; exponent: number; confidence: number }> {
    if (dataPoints.length < 3) {
      throw new Error('Need at least 3 data points for calibration');
    }

    // Simple linear regression on log-log scale
    // log(Sales) = log(coeff) + exponent × log(BSR)
    
    const logBSR = dataPoints.map(d => Math.log(d.bsr));
    const logSales = dataPoints.map(d => Math.log(d.actualSales));

    const n = dataPoints.length;
    const sumLogBSR = logBSR.reduce((a, b) => a + b, 0);
    const sumLogSales = logSales.reduce((a, b) => a + b, 0);
    const sumLogBSRSquared = logBSR.reduce((a, b) => a + b * b, 0);
    const sumProduct = logBSR.reduce((sum, lb, i) => sum + lb * logSales[i], 0);

    // Calculate slope (exponent) and intercept
    const exponent = (n * sumProduct - sumLogBSR * sumLogSales) / 
                     (n * sumLogBSRSquared - sumLogBSR * sumLogBSR);
    
    const logIntercept = (sumLogSales - exponent * sumLogBSR) / n;
    
    // Convert back: coefficient = e^(intercept) / 8900
    const baseCoefficient = 8900;
    const coefficient = Math.exp(logIntercept) / baseCoefficient;

    // Calculate R² for confidence
    const meanLogSales = sumLogSales / n;
    const ssTotal = logSales.reduce((sum, ls) => sum + Math.pow(ls - meanLogSales, 2), 0);
    const ssResidual = logSales.reduce((sum, ls, i) => {
      const predicted = logIntercept + exponent * logBSR[i];
      return sum + Math.pow(ls - predicted, 2);
    }, 0);
    const rSquared = 1 - (ssResidual / ssTotal);
    const confidence = Math.max(0.5, Math.min(0.95, rSquared));

    // Update database
    await this.updateCoefficient(categoryId, coefficient, exponent, confidence);

    return { coefficient, exponent, confidence };
  }
}

export default BSREstimator;
